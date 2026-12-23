"""Generate `data/QUALITY_REPORT.md` — a transparent comparison of canonical
vs. derived screening data.

This is the artifact a reviewer (or reuser of the dataset) reads to
understand what they're getting and what they're not. It is regenerated
deterministically from the canonical and derived files; do not hand-edit.

Inputs (must exist):
  - prisma/prisma_counts.csv
  - data/screening/included_papers.csv
  - data/screening/derived_corpus.csv
  - data/screening/derived_screening_log.csv

Outputs:
  - data/QUALITY_REPORT.md
  - data/screening/match_audit.csv

Usage:
    python scripts/build_quality_report.py
"""

from __future__ import annotations

import csv
import statistics
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from . import build_derived_screening_log as screening
else:
    import build_derived_screening_log as screening

REPO_ROOT = Path(__file__).resolve().parent.parent
PRISMA_CSV = REPO_ROOT / "prisma" / "prisma_counts.csv"
INCLUDED_CSV = REPO_ROOT / "data" / "screening" / "included_papers.csv"
CORPUS_CSV = REPO_ROOT / "data" / "screening" / "derived_corpus.csv"
LOG_CSV = REPO_ROOT / "data" / "screening" / "derived_screening_log.csv"
OUT_MD = REPO_ROOT / "data" / "QUALITY_REPORT.md"
AUDIT_CSV = LOG_CSV.with_name("match_audit.csv")

TOOL_VERSION = "1.1.0"


def load_canonical_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    with PRISMA_CSV.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            counts[row["sub_stage"]] = int(row["count"])
    return counts


def audit_matches(
    included: Path, corpus: Path, saved_log: Path
) -> tuple[list[screening.Row], list[screening.Row]]:
    """Preserve both sets of metadata. Never infer a key from free-text notes."""
    log, _, matches = screening.derive_with_matches(corpus, included)
    saved, _ = screening.read_table(saved_log, screening.LOG_FIELDS)
    if [row for _, row in saved] != log:
        raise ValueError(f"{saved_log}: screening log differs from the offline join")
    by_pmid = {row["pmid"]: row for row in log}
    audit = []
    for paper in screening.read_included(included):
        key = paper["bibtex_key"]
        pmid, method = matches.get(key, ("", "unmatched"))
        record = by_pmid[pmid] if pmid else {}
        flags = []
        shared = total = ""
        if record:
            left = screening.title_tokens(paper["title"])
            right = screening.title_tokens(record["title"])
            shared, total = str(len(left & right)), str(len(left | right))
            if method != "doi_exact":
                flags.append("title_only")
            if not paper["year"] or not record["year"]:
                flags.append("year_missing")
            elif paper["year"] != record["year"]:
                flags.append("year_difference")
            if left != right:
                flags.append("title_tokens_differ")
        else:
            flags.append("unmatched")
        audit.append({
            "bibtex_key": key,
            "subset": paper["subset"],
            "title": paper["title"],
            "year": paper["year"],
            "doi": paper["doi"],
            "snapshot_date": log[0]["screening_date"],
            "snapshot_pmid": pmid,
            "snapshot_match": method,
            "snapshot_title": record.get("title", ""),
            "snapshot_year": record.get("year", ""),
            "snapshot_doi": record.get("doi", ""),
            "shared_title_tokens": shared,
            "union_title_tokens": total,
            "review_flags": "|".join(flags),
        })
    return audit, log


def write_audit(rows: list[screening.Row]) -> None:
    """Replace the saved audit only after writing every row."""
    temp = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=AUDIT_CSV.parent, delete=False
    )
    staging = Path(temp.name)
    try:
        with temp:
            writer = csv.DictWriter(temp, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staging.replace(AUDIT_CSV)
    finally:
        staging.unlink(missing_ok=True)


def main() -> int:
    canonical = load_canonical_counts()
    included, log = audit_matches(INCLUDED_CSV, CORPUS_CSV, LOG_CSV)

    # Identifiability of canonical includes
    n_canonical_total = canonical["total"]
    n_identified = len(included)

    # Subset breakdown
    subset_canonical = {
        "neuroimaging_neurostim": canonical["subset_neuroimaging_neurostim"],
        "psychophysiology_meta_analysis": canonical["subset_psychophysiology_meta_analysis"],
        "behavioral_self_report": canonical["subset_behavioral_self_report"],
        "clinical_patient_populations": canonical["subset_clinical_patient_populations"],
        "prior_meta_analyses": canonical["subset_prior_meta_analyses"],
    }
    subset_identified: dict[str, int] = {k: 0 for k in subset_canonical}
    for r in included:
        subset_identified[r["subset"]] = subset_identified.get(r["subset"], 0) + 1

    # Derived corpus stats
    n_corpus = len(log)
    n_log_include = sum(1 for r in log if r["decision"] == "include")
    n_log_unknown = sum(1 for r in log if r["decision"] == "unknown")

    matched = [r for r in included if r["snapshot_pmid"]]
    n_matched = len(matched)
    n_match_doi = sum(r["snapshot_match"] == "doi_exact" for r in matched)
    n_match_title = n_matched - n_match_doi
    unmatched_keys = sorted(r["bibtex_key"] for r in included if not r["snapshot_pmid"])

    # Year distribution of derived corpus
    years = []
    for r in log:
        try:
            y = int(r["year"])
            if 1900 <= y <= 2100:
                years.append(y)
        except (ValueError, TypeError):
            continue
    year_min = min(years) if years else None
    year_max = max(years) if years else None
    year_median = int(statistics.median(years)) if years else None

    # Top journals
    journal_counts: dict[str, int] = {}
    for r in log:
        j = r["journal"].strip()
        if j:
            journal_counts[j] = journal_counts.get(j, 0) + 1
    top_journals = sorted(journal_counts.items(), key=lambda x: -x[1])[:10]

    # DOI presence in corpus
    n_with_doi = sum(1 for r in log if r.get("doi"))
    n_with_abstract = sum(1 for r in log if r.get("abstract"))

    with CORPUS_CSV.open(encoding="utf-8") as file:
        header = file.readline()
        counts = re.search(r"reported (\d+) matching records", file.readline())
    if not counts or " on " not in header:
        raise ValueError("Missing snapshot provenance")
    snapshot = header.split(" on ")[-1].split()[0]
    reported = int(counts[1])

    md = []
    md.append("# Quality report for the derived screening corpus")
    md.append("")
    md.append("> Generated by `scripts/build_quality_report.py` "
              f"v{TOOL_VERSION} from the {snapshot} PubMed snapshot. Do not hand-edit.")
    md.append("")
    md.append("This report exists so a reviewer can quickly assess what the derived screening dataset is, what it isn't, and how it differs from the canonical PRISMA flow recorded in the manuscript. All numbers below are computed deterministically from the source files.")
    md.append("")

    md.append("## Canonical vs. derived: at a glance")
    md.append("")
    md.append("| | Canonical (manuscript) | Derived (this build) | Drift / explanation |")
    md.append("|---|---|---|---|")
    md.append(f"| Records identified (databases) | {canonical['records_identified_databases']} (5 databases combined) | {n_corpus} (PubMed only) | The searches differ in scope and date. |")
    md.append(f"| Records identified (other) | {canonical['records_identified_other_sources']} (citation tracking) | 0 | Citation tracking not re-implemented in the derivation chain. |")
    md.append(f"| Records in the screening log | {canonical['records_screened']} screened | {n_corpus} saved records | These records have no recovered screening decisions. |")
    md.append(f"| Coverage | {n_canonical_total} reported inclusions | {n_log_include} reconstructed links | The curated list identifies {n_identified} papers. |")
    md.append("")

    md.append(f"The snapshot reports **{reported:,} hits** and contains **{n_corpus:,} records**. The difference of {reported - n_corpus} is unexplained. The log covers only the saved records.")
    md.append("")
    md.append("## Identifiable canonical includes")
    md.append("")
    md.append(
        f"The historical flow reports **{n_canonical_total} inclusions**. "
        f"The [curated list](screening/included_papers.csv) identifies **{n_identified} papers**. "
        "The flow counts some papers more than once. Subtracting these totals cannot "
        "establish how many papers are missing or eligible."
    )
    md.append("")
    md.append("| Subset | Historical count | Curated papers | Linked papers |")
    md.append("|---|---:|---:|---:|")
    for name, canon in subset_canonical.items():
        ident = subset_identified.get(name, 0)
        linked = sum(row["subset"] == name for row in matched)
        md.append(f"| {name} | {canon} | {ident} | {linked} |")
    md.append(f"| **Total** | **{n_canonical_total}** | **{n_identified}** | **{n_matched}** |")
    md.append("")
    md.append("The historical psychophysiology count of nine includes three comparisons from Kircanski 2012 and one from McRae 2010. The list identifies seven papers. The revised analysis excludes the unrecoverable McRae estimate, leaving eight contrasts from six studies. Subset counts and unique papers therefore use different units.")
    md.append("")

    md.append("## Matches in the saved snapshot")
    md.append("")
    md.append(
        f"The [match audit](screening/match_audit.csv) links **{n_matched} of {n_identified}** "
        f"curated papers to saved records ({n_match_doi} by DOI and {n_match_title} by title). "
        "Compare the original fields side by side before reuse. "
        "The [field guide](screening/README.md#check-a-link) explains the review flags."
    )
    md.append("")
    flagged = [row for row in matched if row["review_flags"]]
    if flagged:
        md.append("| Curated key | PMID | Curated year | Snapshot year | Review flags |")
        md.append("|---|---|---|---|---|")
        for row in flagged:
            flags = row["review_flags"].replace("|", ", ")
            md.append(
                f"| `{row['bibtex_key']}` | {row['snapshot_pmid']} | {row['year']} | "
                f"{row['snapshot_year']} | `{flags}` |"
            )
        md.append("")
    if unmatched_keys:
        md.append(f"**Identifiable includes without a match in the saved snapshot** ({len(unmatched_keys)}):")
        md.append("")
        for k in unmatched_keys:
            md.append(f"- `{k}`")
        md.append("")
        md.append(
            "The saved files cannot explain why a paper lacks a match. "
            "Keep these papers separate from the unmatched PubMed records, "
            "whose eligibility is unknown."
        )
    md.append("")

    md.append("## Derived corpus characteristics")
    md.append("")
    md.append(f"- Records: **{n_corpus}**")
    md.append(f"- Records with DOI: **{n_with_doi}** ({100 * n_with_doi / max(n_corpus, 1):.1f}%)")
    md.append(f"- Records with abstract: **{n_with_abstract}** ({100 * n_with_abstract / max(n_corpus, 1):.1f}%)")
    if year_min is not None:
        md.append(f"- Year range: **{year_min}–{year_max}** (median {year_median})")
    md.append("")
    md.append("**Top journals in the corpus:**")
    md.append("")
    md.append("| Journal | Records |")
    md.append("|---|---:|")
    for j, n in top_journals:
        md.append(f"| {j} | {n} |")
    md.append("")

    md.append("## Class balance")
    md.append("")
    md.append("| decision | rows | % |")
    md.append("|---|---:|---:|")
    md.append(f"| include | {n_log_include} | {100 * n_log_include / n_corpus:.2f}% |")
    md.append(f"| unknown | {n_log_unknown} | {100 * n_log_unknown / n_corpus:.2f}% |")
    md.append("")
    md.append("This is a **positive-unlabeled** dataset. The proportion of eligible studies among unmatched records is unknown. Do not treat these rows as verified exclusions.")
    md.append("")

    md.append("## What this dataset is NOT")
    md.append("")
    md.append("- **Not a record of original screening decisions.** The original 1,571 title/abstract decisions and 282 full-text decisions were not preserved in shareable form. Aggregate counts in `prisma/prisma_counts.csv` are canonical; per-paper decisions are not.")
    md.append("- The original five-database search and the later PubMed snapshot cover different records.")
    md.append("- Review title-based matches manually before reuse.")
    md.append("")

    md.append("## Reproducibility")
    md.append("")
    md.append("```bash")
    md.append("python scripts/reproduce.py verify  # compare in isolation")
    md.append("python scripts/reproduce.py build   # refresh generated files offline")
    md.append("```")
    md.append("")
    md.append("Both commands use the saved snapshot. A separate live query writes to `work/` and never changes this report.")
    md.append("")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    write_audit(included)
    print(f"[OK] Wrote {AUDIT_CSV.relative_to(REPO_ROOT)} ({n_identified} papers)")
    OUT_MD.write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(f"[OK] Wrote {OUT_MD.relative_to(REPO_ROOT)} ({len(md)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
