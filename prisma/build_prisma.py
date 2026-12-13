"""PRISMA 2020 flow diagram + plain-text counts file.

Reads canonical counts from `prisma/prisma_counts.csv` (the structured source
of truth) and emits two outputs:

    1. `prisma/prisma_counts.txt` — legacy human-readable format
    2. `figures/prisma_flow.png` and `.pdf` — the PRISMA flow diagram

If `data/screening/derived_screening_log.csv` exists (produced by the Phase-2
derivation chain), the script also emits a `prisma_counts.derived.txt` with
the screening log's counts for comparison. Drift between canonical and
derived counts is informational, not error.

Usage:
    python prisma/build_prisma.py

Reproducibility:
    The two text reports use LF endings. Rendering omits PDF timestamps;
    figure bytes can still differ across platforms, fonts and library versions.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import matplotlib.patches as patches
from matplotlib.figure import Figure

REPO_ROOT = Path(__file__).resolve().parent.parent
COUNTS_CSV = REPO_ROOT / "prisma" / "prisma_counts.csv"
COUNTS_TXT = REPO_ROOT / "prisma" / "prisma_counts.txt"
FIGURES_DIR = REPO_ROOT / "figures"
DERIVED_LOG = REPO_ROOT / "data" / "screening" / "derived_screening_log.csv"
DERIVED_TXT = REPO_ROOT / "prisma" / "prisma_counts.derived.txt"

STAGES = {
    "identification": (
        "records_identified_databases",
        "records_identified_other_sources",
        "duplicates_removed",
    ),
    "screening": ("records_screened", "records_excluded_at_ti_ab"),
    "eligibility": ("full_text_assessed", "full_text_excluded"),
    "exclusion_breakdown": (
        "no_al_manipulation",
        "no_phys_neural_outcome",
        "review_without_primary_data",
        "non_english",
        "duplicate_sample",
        "insufficient_data_for_extraction",
    ),
    "included": (
        "total",
        "subset_neuroimaging_neurostim",
        "subset_psychophysiology_meta_analysis",
        "subset_behavioral_self_report",
        "subset_clinical_patient_populations",
        "subset_prior_meta_analyses",
    ),
}


def load_counts(csv_path: Path) -> dict[str, int]:
    """Require exactly one nonnegative count for each canonical sub-stage."""
    counts: dict[str, int] = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, strict=True)
        if sorted(reader.fieldnames or []) != ["count", "description", "stage", "sub_stage"]:
            raise ValueError(f"{csv_path}: expected stage, sub_stage, count and description")
        for row in reader:
            where = f"{csv_path}:{reader.line_num}"
            if None in row or None in row.values():
                raise ValueError(f"{where}: malformed PRISMA row")
            key = row["sub_stage"]
            if key not in STAGES.get(row["stage"], ()):
                raise ValueError(f"{where}: unexpected stage/sub_stage: {row['stage']}/{key}")
            if key in counts:
                raise ValueError(f"{where}: duplicate sub_stage {key!r}")
            if not row["count"].isascii() or not row["count"].isdecimal():
                raise ValueError(f"{where}: {key} must be a nonnegative integer")
            counts[key] = int(row["count"])
    missing = [key for group in STAGES.values() for key in group if key not in counts]
    if missing:
        raise ValueError(f"{csv_path}: missing sub_stage(s): {', '.join(missing)}")
    return counts


def assert_internal_consistency(c: dict[str, int]) -> None:
    """Check all flow identities, even under python -O."""
    def check(key: str, expected: int, calculation: str) -> None:
        if c[key] != expected:
            raise ValueError(f"{key} ({c[key]}) != {calculation} ({expected})")

    expected_screened = (
        c["records_identified_databases"]
        + c["records_identified_other_sources"]
        - c["duplicates_removed"]
    )
    check("records_screened", expected_screened, "identified - duplicates")
    expected_full_text = c["records_screened"] - c["records_excluded_at_ti_ab"]
    check("full_text_assessed", expected_full_text, "screened - excluded_ti_ab")
    breakdown = sum(c[k] for k in STAGES["exclusion_breakdown"])
    check("full_text_excluded", breakdown, "sum of exclusion reasons")
    check("total", c["full_text_assessed"] - c["full_text_excluded"], "assessed - excluded")
    subsets = sum(c[k] for k in STAGES["included"] if k != "total")
    check("total", subsets, "sum of synthesis subsets")


def write_text_counts(c: dict[str, int], out: Path) -> None:
    """Write the legacy human-readable counts file."""
    lines = [
        "PRISMA 2020 counts - affect labeling systematic review",
        "=" * 60,
        f"Records identified (databases)        : {c['records_identified_databases']}",
        f"Records identified (other sources)    : {c['records_identified_other_sources']}",
        f"Duplicates removed                    : {c['duplicates_removed']}",
        f"Records screened (title/abstract)     : {c['records_screened']}",
        f"Excluded at title/abstract            : {c['records_excluded_at_ti_ab']}",
        f"Full-text assessed                    : {c['full_text_assessed']}",
        f"Full-text excluded total              : {c['full_text_excluded']}",
        f"  - did not manipulate AL             : {c['no_al_manipulation']}",
        f"  - no physiological/neural outcome   : {c['no_phys_neural_outcome']}",
        f"  - review without primary data       : {c['review_without_primary_data']}",
        f"  - non-English                       : {c['non_english']}",
        f"  - duplicate sample                  : {c['duplicate_sample']}",
        f"  - insufficient data for ES          : {c['insufficient_data_for_extraction']}",
        f"Included in synthesis                 : {c['total']}",
        f"  Neuroimaging/neurostim              : {c['subset_neuroimaging_neurostim']}",
        f"  Psychophysiology (meta-analysis)    : {c['subset_psychophysiology_meta_analysis']}",
        f"  Behavioral/self-report              : {c['subset_behavioral_self_report']}",
        f"  Clinical & patient populations      : {c['subset_clinical_patient_populations']}",
        f"  Existing meta-analyses              : {c['subset_prior_meta_analyses']}",
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def render_figure(c: dict[str, int], outdir: Path) -> None:
    """Render the PRISMA 2020 flow diagram to PNG + PDF."""
    fig = Figure(figsize=(10, 12))
    ax = fig.subplots()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 14)
    ax.axis("off")

    def box(x, y, w, h, text, color="#f0f0f0", edge="black"):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.05",
            linewidth=1.2, edgecolor=edge, facecolor=color,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=9, wrap=True)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=1.2, color="black"))

    phase_x, phase_w = 0.0, 0.4
    ax.text(phase_x + phase_w / 2, 12.6, "Identification",
            fontsize=10, weight="bold", rotation=90, va="center")
    ax.text(phase_x + phase_w / 2, 9.5, "Screening",
            fontsize=10, weight="bold", rotation=90, va="center")
    ax.text(phase_x + phase_w / 2, 6.0, "Eligibility",
            fontsize=10, weight="bold", rotation=90, va="center")
    ax.text(phase_x + phase_w / 2, 1.15, "Included",
            fontsize=10, weight="bold", rotation=90, va="center")

    box(2.2, 12.0, 3.0, 1.4,
        f"Records identified through\ndatabase searching\n(n = {c['records_identified_databases']})",
        color="#e8f0fe")
    box(5.6, 12.0, 3.0, 1.4,
        f"Additional records identified\nthrough other sources\n(n = {c['records_identified_other_sources']})",
        color="#e8f0fe")

    box(3.5, 9.8, 4.2, 1.3,
        f"Records after duplicates removed\n(n = {c['records_screened']})",
        color="#fff4e6")
    arrow(3.7, 12.0, 4.5, 11.1)
    arrow(7.1, 12.0, 6.5, 11.1)

    box(3.5, 7.6, 4.2, 1.3,
        f"Records screened\n(title and abstract)\n(n = {c['records_screened']})",
        color="#fff4e6")
    arrow(5.6, 9.8, 5.6, 8.9)
    box(8.0, 7.6, 1.8, 1.3,
        f"Records excluded\n(n = {c['records_excluded_at_ti_ab']})",
        color="#fce4ec")
    arrow(7.7, 8.25, 8.0, 8.25)

    box(3.5, 5.4, 4.2, 1.3,
        f"Full-text articles\nassessed for eligibility\n(n = {c['full_text_assessed']})",
        color="#fff4e6")
    arrow(5.6, 7.6, 5.6, 6.7)

    excl_text = (
        f"Full-text excluded\n(n = {c['full_text_excluded']}):\n"
        f"- No AL manip. ({c['no_al_manipulation']})\n"
        f"- No physiol/neural ({c['no_phys_neural_outcome']})\n"
        f"- Review only ({c['review_without_primary_data']})\n"
        f"- Non-English ({c['non_english']})\n"
        f"- Duplicate sample ({c['duplicate_sample']})\n"
        f"- Insuff. data ({c['insufficient_data_for_extraction']})"
    )
    box(8.0, 4.5, 1.85, 2.6, excl_text, color="#fce4ec")
    arrow(7.7, 6.05, 8.0, 6.05)

    box(3.5, 3.0, 4.2, 1.3,
        f"Studies included in qualitative\nsynthesis (n = {c['total']})",
        color="#e6f4ea")
    arrow(5.6, 5.4, 5.6, 4.3)

    box(0.6, 0.5, 1.7, 1.3,
        f"Neuroimaging\n& neurostim.\n(n = {c['subset_neuroimaging_neurostim']})",
        color="#e6f4ea")
    box(2.45, 0.5, 1.7, 1.3,
        f"Psychophys.\nmeta-analysis\n(n = {c['subset_psychophysiology_meta_analysis']})",
        color="#e6f4ea")
    box(4.3, 0.5, 1.7, 1.3,
        f"Behavioral &\nself-report\n(n = {c['subset_behavioral_self_report']})",
        color="#e6f4ea")
    box(6.15, 0.5, 1.7, 1.3,
        f"Clinical &\npatient pops.\n(n = {c['subset_clinical_patient_populations']})",
        color="#e6f4ea")
    box(8.0, 0.5, 1.7, 1.3,
        f"Existing meta-\nanalyses synth.\n(n = {c['subset_prior_meta_analyses']})",
        color="#e6f4ea")
    for x in [1.45, 3.3, 5.15, 7.0, 8.85]:
        arrow(5.6, 3.0, x, 1.8)

    ax.set_title("PRISMA 2020 flow diagram", fontsize=12, weight="bold", pad=10)

    outdir.mkdir(exist_ok=True)
    fig.savefig(outdir / "prisma_flow.png", dpi=200, bbox_inches="tight")
    fig.savefig(outdir / "prisma_flow.pdf", bbox_inches="tight", metadata={"CreationDate": None})


def skip_comment_lines(fh) -> int:
    """Advance `fh` past leading '#' provenance lines; return how many were skipped.

    Mirrors the approach in scripts/validate_screening_log.py: the derived
    screening log and corpus carry a provenance header of '#'-prefixed lines
    before the CSV header row, which csv.DictReader would otherwise treat as
    data (inflating the row count and hiding the real column names).
    """
    skipped = 0
    while True:
        pos = fh.tell()
        line = fh.readline()
        if not line:
            break
        if line.startswith("#"):
            skipped += 1
            continue
        fh.seek(pos)
        break
    return skipped


def derived_comparison(canonical: dict[str, int], path: Path) -> str:
    """Summarize the saved positive-unlabelled log without rerunning the query."""
    seen: set[str] = set()
    decisions: Counter[str] = Counter()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        offset = skip_comment_lines(fh)
        reader = csv.DictReader(fh, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not {"record_id", "decision"} <= set(fields):
            raise ValueError(f"{path}: expected unique columns including record_id and decision")
        for row in reader:
            where = f"{path}:{offset + reader.line_num}"
            if None in row or None in row.values():
                raise ValueError(f"{where}: malformed screening row")
            record_id = row["record_id"].strip()
            if not record_id or record_id in seen:
                raise ValueError(f"{where}: missing or duplicate record_id {record_id!r}")
            seen.add(record_id)
            if row["decision"] not in {"include", "unknown"}:
                raise ValueError(f"{where}: expected an include or unknown decision")
            decisions[row["decision"]] += 1
    if not seen:
        raise ValueError(f"{path}: empty derived screening log")

    lines = [
        "PRISMA counts - canonical vs. derived comparison",
        "=" * 60,
        "Canonical counts come from prisma_counts.csv and cover the original review.",
        "Derived counts summarize the saved PubMed-only reconstruction in",
        "data/screening/derived_screening_log.csv. No live query runs here.",
        "Only identifiable matches are labelled include. Unmatched records remain",
        "unknown because the original per-record screening decisions are unavailable.",
        "",
        f"Records (canonical, identified-databases) : {canonical['records_identified_databases']}",
        f"Records (derived, total in corpus)        : {len(seen)}",
        f"Included (canonical, all subsets)         : {canonical['total']}",
        f"Included (derived, label=include)         : {decisions['include']}",
        f"Unknown (derived, label=unknown)          : {decisions['unknown']}",
        f"Excluded (canonical, ti-ab + full-text)   : "
        f"{canonical['records_excluded_at_ti_ab'] + canonical['full_text_excluded']}",
        "The reconstruction supplies no confirmed exclusion labels.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    try:
        counts = load_counts(COUNTS_CSV)
        assert_internal_consistency(counts)
        comparison = derived_comparison(counts, DERIVED_LOG) if DERIVED_LOG.exists() else None
    except (OSError, ValueError, csv.Error) as error:
        sys.stderr.write(f"FAIL: {error}\n")
        return 1

    write_text_counts(counts, COUNTS_TXT)
    render_figure(counts, FIGURES_DIR)
    if comparison is not None:
        DERIVED_TXT.write_text(comparison, encoding="utf-8", newline="\n")

    print(f"[OK] Wrote {COUNTS_TXT.relative_to(REPO_ROOT)}")
    print(f"[OK] Wrote {(FIGURES_DIR / 'prisma_flow.png').relative_to(REPO_ROOT)}")
    print(f"[OK] Wrote {(FIGURES_DIR / 'prisma_flow.pdf').relative_to(REPO_ROOT)}")
    if comparison is not None:
        print(f"[OK] Wrote {DERIVED_TXT.relative_to(REPO_ROOT)} (canonical vs. derived)")
    else:
        print("[SKIP] No derived screening log. The comparison was not refreshed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
