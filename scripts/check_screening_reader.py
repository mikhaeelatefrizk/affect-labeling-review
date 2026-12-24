"""Optional offline browser regression for the standalone screening reader.

    python -B scripts/check_screening_reader.py --engine chromium
    python -B scripts/check_screening_reader.py --engine all

Requires Python Playwright 1.48+ and the selected local browser binaries.
Uses only fictional reports and the sibling HTML file. Installs nothing.
"""

import argparse
import json
from pathlib import Path


READER = Path(__file__).with_name("screening-reader.html").resolve()
ENGINES = ("chromium", "firefox", "webkit")


def fictional_report():
    """One row beyond the page boundary. Colons in IDs are valid JSON data."""
    return {
        "format": "screening-comparison-v1",
        "stage": "title_abstract",
        "sha256": {"corpus": "1" * 64, "a": "2" * 64, "b": "3" * 64},
        "coverage": {"candidates": 26, "rows_a": 26, "rows_b": 26, "comparable": 26,
                     "not_comparable": 0, "outside_corpus": 0},
        "complete_coverage": True,
        "decisions_a_by_b": {"include": {"include": 0, "exclude": 26},
                             "exclude": {"include": 0, "exclude": 0}},
        "same_decision": 0,
        "flag_counts": {"different_decisions": 26},
        "review": [
            {"record_id": f"example:{i}", "comparable": True, "flags": ["different_decisions"],
             "a": {"decision_stage": "title_abstract", "decision": "include",
                   "synthesis_subset": "behavioral_self_report"},
             "b": {"decision_stage": "title_abstract", "decision": "exclude",
                   "exclusion_reason": "off_topic"}}
            for i in range(1, 27)
        ],
        "scope": "Record-level counts only. Different codes cannot establish independent review. "
                 "A shared DOI is a warning. Flags can overlap. No decisions were resolved.",
    }


def check_layout(page):
    clipped = page.evaluate("""async () => {
        await document.fonts.ready;
        const controls = 'header, main, button, .picker, #query, select, .item, th, td, .count, details';
        return [...document.querySelectorAll(controls)].filter(el => {
            const box = el.getBoundingClientRect();
            return box.left < -1 || box.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1;
        }).map(el => el.id || el.tagName);
    }""")
    assert not clipped, f"Clipped content: {clipped}"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def check_examples(page, expect):
    element = page.locator
    expect(element("#scores .count")).to_have_text(["6 of 8", "4 of 6", "6"])
    expect(element("#matrix td")).to_have_text(["2", "1", "1", "2"])
    check_layout(page)
    page.keyboard.press("Tab")
    for control in ("lang", "partial", "paired"):
        expect(element("#" + control)).to_be_focused()
        if control != "paired":
            page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(element("#scores .count")).to_have_text(["8 of 8", "5 of 8", "5"])
    page.keyboard.press("Tab")
    expect(element("#file")).to_be_focused()
    expect(element(".picker")).to_have_css("outline-style", "solid")
    page.keyboard.press("Tab")
    expect(element("#filter")).to_be_focused()
    element("#filter").select_option("different_decisions")
    expect(element("#records bdi")).to_have_text(["T05", "T06", "T08"])
    element("#query").fill(" t06 ")
    element("#lang").press("Enter")
    expect(element("html")).to_have_attribute("lang", "ar")
    expect(element("html")).to_have_attribute("dir", "rtl")
    expect(element("#filter")).to_have_value("different_decisions")
    expect(element("#query")).to_have_value(" t06 ")
    expect(element("#records bdi")).to_have_text("T06")
    expect(element("#shown")).to_have_text("عرض 1–1 من 1")
    page.emulate_media(color_scheme="dark")
    expect(element("body")).to_have_css("background-color", "rgb(29, 29, 33)")
    check_layout(page)
    page.set_viewport_size({"width": 1366, "height": 850})
    check_layout(page)
    element("#lang").press("Enter")
    expect(element("html")).to_have_attribute("dir", "ltr")
    check_layout(page)


def check_imports(page, expect):
    element = page.locator
    report = fictional_report()
    valid = json.dumps(report).encode("utf-8")

    def load(payload):
        element("#file").set_input_files(
            {"name": "fiction.json", "mimeType": "application/json", "buffer": payload}
        )

    load(valid)
    expect(element("#shown")).to_have_text("Showing 1–25 of 26")
    expect(element("#records li")).to_have_count(25)
    expect(element("#query")).to_have_value("")
    expect(element("#filter")).to_have_value("")
    element("#next").press("Enter")
    expect(element("#shown")).to_be_focused()
    expect(element("#records bdi")).to_have_text("example:26")
    expect(element("#next")).to_be_disabled()
    element("#prev").press("Enter")
    expect(element("#shown")).to_be_focused()
    expect(element("#records li")).to_have_count(25)

    invalid = [
        b"{", b"\xff{}",
        json.dumps({**report, "same_decision": 1}).encode(),
        b'{"same_decision":1,' + valid[1:],
        valid.replace(b'"rows_a": 26', br'"rows_\u0061": 1,"rows_a": 26', 1),
    ]
    for payload in invalid:
        load(valid)
        expect(element("#kind")).to_have_text("Local report · private")
        element("#provenance").press("Enter")
        expect(element("#hashes code")).to_have_text(list(report["sha256"].values()))
        load(payload)
        expect(element("#alert")).to_contain_text("Cannot display")
        expect(element("#screen")).to_be_hidden()
        expect(element("#file")).to_have_value("")
        for field in ("scores", "records", "matrix", "hashes", "filter", "shown", "diagnostic"):
            expect(element("#" + field)).to_be_empty()
    element("#partial").press("Enter")
    expect(element("#alert")).to_be_empty()
    expect(element("#scores .count")).to_have_text(["6 of 8", "4 of 6", "6"])


def run(playwright, engine, expect):
    errors = []

    def serve_reader(route):
        if route.request.url == READER.as_uri() and route.request.method == "GET":
            return route.fulfill(content_type="text/html; charset=utf-8", body=READER.read_bytes())
        errors.append("Unexpected request")
        route.abort()

    def block_socket(socket):
        errors.append("Unexpected socket")
        socket.close()

    browser = getattr(playwright, engine).launch(headless=True)
    try:
        context = browser.new_context(
            viewport={"width": 320, "height": 568}, color_scheme="light",
            service_workers="block", accept_downloads=False,
        )
        context.route("**/*", serve_reader)
        context.route_web_socket("**/*", block_socket)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(READER.as_uri())
        check_examples(page, expect)
        check_imports(page, expect)
        assert page.url == READER.as_uri()
        assert not errors, errors
        print(f"PASS {engine} {browser.version}: layout, keyboard, RTL, filters, paging and file checks")
    finally:
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", choices=(*ENGINES, "all"), default="chromium")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization to keep assertions active.")
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        parser.error("This optional check requires Python Playwright 1.48+ and local browser binaries.")
    with sync_playwright() as playwright:
        for engine in ENGINES if args.engine == "all" else (args.engine,):
            run(playwright, engine, expect)


if __name__ == "__main__":
    main()
