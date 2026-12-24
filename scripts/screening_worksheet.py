"""Recheck two original screening logs and export their flagged records for discussion.

No decision is resolved. Keep the comparison report, source files and worksheet private.
"""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

if __package__:
    from . import compare_screening as comparator
else:
    # In isolated mode Python omits the script directory from the import path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import compare_screening as comparator


VOTE_FIELDS = ("decision_stage", "decision", "synthesis_subset", "exclusion_reason")
BLANK_FIELDS = ("action_taken", "final_decision", "final_subset", "final_reason",
                "rationale", "adjudicator_code", "resolution_date")
COLUMNS = (
    "case_id", "record_key", "stage", "status", "flags", "next_step",
    *(side + "_" + name for side in ("a", "b") for name in VOTE_FIELDS),
    *BLANK_FIELDS,
    "report_sha256", "corpus_sha256", "a_sha256", "b_sha256",
)


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise comparator.Invalid("repeated JSON field in comparison report")
        fields[key] = value
    return fields


def canonical(value):
    # Compare types as well as values. In Python True == 1 and 0 == 0.0.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def verify_report(path, expected):
    if not path.is_file():
        raise comparator.Invalid("expected a saved comparison report")
    raw = path.read_bytes()
    try:
        supplied = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        if not isinstance(supplied, dict) or supplied.get("format") != expected["format"]:
            raise comparator.Invalid("expected a screening-comparison-v1 report")
        if supplied.get("stage") != expected["stage"] or supplied.get("sha256") != expected["sha256"]:
            raise comparator.Invalid("check the stage, original CSV bytes and reviewer order against the report")
        if canonical(supplied) != canonical(expected):
            raise comparator.Invalid("report contents differ from the recomputed comparison")
    except (ValueError, RecursionError):
        raise comparator.Invalid("invalid comparison JSON") from None
    return hashlib.sha256(raw).hexdigest()


def task(item):
    flags = item["flags"]
    if "outside_corpus" in flags:
        return "outside_corpus", "check_candidate_list"
    if not item["comparable"]:
        return "unpaired", "check_inputs_and_rerun"
    if "shared_doi" in flags:
        return "paired", "verify_doi_then_discuss" if len(flags) > 1 else "verify_doi"
    return "paired", "discuss_difference"


def worksheet_row(item, report, report_hash):
    key = item["record_id"]
    hashes = report["sha256"]
    # Bind the ID to the exact three inputs and stage, independent of output
    # names, JSON whitespace, row number in the worksheet or export date.
    identity = ["screening-case-v1", report["stage"], key, hashes]
    case = hashlib.sha256(canonical(identity)).hexdigest()
    status, next_step = task(item)
    # Only the record ID is user text. A fixed label prevents formula and
    # number/date interpretation even for IDs like -1-2, 0031 or 3E7.
    return [
        "case:" + case, "id:" + key, report["stage"], status, " | ".join(item["flags"]), next_step,
        *((item[side] or {}).get(field, "") for side in ("a", "b") for field in VOTE_FIELDS),
        *([""] * len(BLANK_FIELDS)),
        "sha256:" + report_hash, *("sha256:" + hashes[k] for k in ("corpus", "a", "b")),
    ]


def write_new(output, rows):
    """Publish only a completed sheet, even if the destination appears mid-export."""
    if os.path.lexists(output):
        raise FileExistsError
    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=output.parent,
                                         prefix=".worksheet-", suffix=".tmp", delete=False) as stream:
            pending = Path(stream.name)
            writer = csv.writer(stream, lineterminator="\r\n")
            writer.writerow(COLUMNS)
            writer.writerows(rows)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == "nt":
            # Windows rename rejects an existing destination. POSIX rename
            # replaces one, so require an exclusive hard link on that platform.
            os.rename(pending, output)
            pending = None
        elif hasattr(os, "link"):
            os.link(pending, output)
        else:
            raise comparator.Invalid("cannot safely create a new worksheet on this platform")
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def export(corpus, log_a, log_b, stage, report_path, output):
    expected = comparator.compare(corpus, log_a, log_b, stage)
    report_hash = verify_report(report_path, expected)
    items = expected["review"]
    if output.suffix.lower() != ".csv":
        raise comparator.Invalid("choose a new .csv destination")
    # Fail before creating a file if a common spreadsheet would truncate it.
    if len(items) >= 1_048_576 or any(len("id:" + item["record_id"]) > 32_767 for item in items):
        raise comparator.Invalid("worksheet would exceed spreadsheet row or cell limits")

    write_new(output, (worksheet_row(item, expected, report_hash) for item in items))
    return expected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--corpus", type=Path, required=True, help="Original candidate CSV")
    parser.add_argument("--stage", choices=comparator.STAGES, required=True)
    parser.add_argument("a", type=Path, help="Original first reviewer CSV")
    parser.add_argument("b", type=Path, help="Original second reviewer CSV")
    parser.add_argument("--report", type=Path, required=True, help="Saved compare_screening.py JSON")
    parser.add_argument("--output", type=Path, required=True, help="New private worksheet CSV")
    args = parser.parse_args(argv)
    try:
        report = export(args.corpus, args.a, args.b, args.stage, args.report, args.output)
    except comparator.Invalid as exc:
        parser.error(str(exc))
    except FileExistsError:
        parser.error("output already exists. Choose a new file")
    except (OSError, NotImplementedError, UnicodeError, csv.Error):
        parser.error("check readable UTF-8 files and a writable local folder supporting exclusive file creation")
    coverage = report["coverage"]
    print(f"Report verified. Comparable candidates {coverage['comparable']} of {coverage['candidates']}. "
          f"Outside the corpus: {coverage['outside_corpus']}.")
    if report["review"]:
        print(f"Flagged records written: {len(report['review'])}. No decisions resolved.")
    else:
        print("No flagged records. Header only. Retain the comparison report for provenance.")
    return 0 if report["complete_coverage"] else 1


if __name__ == "__main__":
    sys.exit(main())
