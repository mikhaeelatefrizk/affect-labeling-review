"""Trace each pooled contrast to its bibliography, screening and bias records."""

from __future__ import annotations

import csv
import runpy
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

if __package__:
    from . import build_derived_screening_log as screening
else:
    import build_derived_screening_log as screening

ROOT = Path(__file__).resolve().parents[1]
# The bias table has no bibliography key. Require an exact, reviewed label
# for each study instead of guessing by surname, row position or year.
BIAS_LABELS = {
    "kircanski2012": "Kircanski et al. (2012)",
    "tabibnia2008": "Tabibnia et al. (2008) Exp 2",
    "niles2015": "Niles et al. (2015)",
    "plaisted2022": "Plaisted, Waite, & Creswell (2022)",
    "fitzpatrick2019": "Fitzpatrick et al. (2019)",
    "matejka2013": "Matejka et al. (2013)",
}
BIAS_FIELDS = (
    "study",
    "design",
    "domain_1",
    "domain_2",
    "domain_3",
    "domain_4",
    "domain_5",
    "overall",
    "key_concerns",
)
FIELDS = (
    "study",
    "study_id",
    "contrasts_in_study",
    "title",
    "year",
    "doi",
    "snapshot_date",
    "snapshot_pmid",
    "snapshot_match",
    "bias_study",
    "bias_overall",
)
Row = dict[str, str]


def sources(root: Path) -> list[Row]:
    """Join using the same study IDs and match decisions as the offline build."""
    data = root / "data/screening"
    included = data / "included_papers.csv"
    papers = {p["bibtex_key"]: p for p in screening.read_included(included)}
    log, _, matches = screening.derive_with_matches(
        data / "derived_corpus.csv", included
    )
    ratings, _ = screening.read_table(
        root / "supplementary/risk_of_bias.csv", BIAS_FIELDS
    )
    # Load the hand-entered rows without running the model or writing its files.
    analysis = runpy.run_path(str(root / "meta-analysis/run_meta_analysis.py"))
    return link_contrasts(
        analysis["studies"],
        papers,
        [r for _, r in ratings],
        matches,
        log[0]["screening_date"],
    )


def link_contrasts(
    contrasts: list[dict[str, Any]],
    papers: dict[str, Row],
    ratings: list[Row],
    matches: dict[str, tuple[str, str]],
    date: str,
) -> list[Row]:
    bias = {r["study"]: r["overall"] for r in ratings}
    if len(bias) != len(ratings):
        raise ValueError("Duplicate study label in the risk-of-bias table")
    counts = Counter(c["study_id"] for c in contrasts)
    if not counts or len({c["study"] for c in contrasts}) != len(contrasts):
        raise ValueError("Missing or duplicate contrasts")
    if set(counts) != set(BIAS_LABELS) or len(set(BIAS_LABELS.values())) != len(counts):
        raise ValueError("Review the one-to-one study and bias label mapping")

    rows = []
    for contrast in contrasts:
        key = contrast["study_id"]
        paper = papers.get(key)
        if (
            not paper
            or paper["subset"] != "psychophysiology_meta_analysis"
            or paper["year"] != str(contrast["year"])
        ):
            raise ValueError(f"Missing or inconsistent publication for {key}")
        label = BIAS_LABELS[key]
        if not bias.get(label, "").strip():
            raise ValueError(f"Missing risk-of-bias rating for {key}")
        pmid, strategy = matches.get(key, ("", "unmatched"))
        rows.append(
            {
                "study": contrast["study"],
                "study_id": key,
                "contrasts_in_study": str(counts[key]),
                "title": paper["title"],
                "year": paper["year"],
                "doi": paper["doi"],
                "snapshot_date": date,
                "snapshot_pmid": pmid,
                "snapshot_match": strategy,
                "bias_study": label,
                "bias_overall": bias[label],
            }
        )
    return rows


def main() -> None:
    rows = sources(ROOT)
    target = ROOT / "meta-analysis/contrast_sources.csv"
    tmp = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=target.parent, delete=False
    )
    staging = Path(tmp.name)
    try:
        with tmp:
            writer = csv.DictWriter(tmp, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)
    print(f"[OK] Linked {len(rows)} pooled contrasts to {len(BIAS_LABELS)} studies.")


if __name__ == "__main__":
    main()
