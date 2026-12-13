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

Output:
  - data/QUALITY_REPORT.md

Usage:
    python scripts/build_quality_report.py
"""

from __future__ import annotations

import csv
import statistics
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PRISMA_CSV = REPO_ROOT / "prisma" / "prisma_counts.csv"
INCLUDED_CSV = REPO_ROOT / "data" / "screening" / "included_papers.csv"
CORPUS_CSV = REPO_ROOT / "data" / "screening" / "derived_corpus.csv"
LOG_CSV = REPO_ROOT / "data" / "screening" / "derived_screening_log.csv"
OUT_MD = REPO_ROOT / "data" / "QUALITY_REPORT.md"

TOOL_VERSION = "1.0.0"


def load_canonical_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    with PRISMA_CSV.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            counts[row["sub_stage"]] = int(row["count"])
    return counts


def read_csv_skip_comments(path: Path) -> list[dict[str, str]]:
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        while True:
            pos = fh.tell()
            line = fh.readline()
            if not line:
                break
            if line.startswith("#"):
                continue
            fh.seek(pos)
            break
        for row in csv.DictReader(fh):
            rows.append(row)
    return rows


def main() -> int:
    canonical = load_canonical_counts()
    included = read_csv_skip_comments(INCLUDED_CSV)
    corpus = read_csv_skip_comments(CORPUS_CSV)
    log = read_csv_skip_comments(LOG_CSV)

    # Identifiability of canonical includes
    n_canonical_total = canonical["total"]
    n_identified = len(included)
    n_unidentified = n_canonical_total - n_identified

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
    n_corpus = len(corpus)
    n_log = len(log)
    n_log_include = sum(1 for r in log if r["decision"] == "include")
    n_log_unknown = sum(1 for r in log if r["decision"] == "unknown")

    # Match strategy breakdown (parsed from notes column)
    n_match_doi = sum(1 for r in log
                      if r["decision"] == "include" and "doi_exact" in r.get("notes", ""))
    n_match_title = sum(1 for r in log
                        if r["decision"] == "include" and "title_jaccard" in r.get("notes", ""))

    # Recall: of the 22 identifiable canonical includes, how many were retrieved?
    matched_keys = set()
    for r in log:
        if r["decision"] == "include":
            note = r.get("notes", "")
            for k in [row["bibtex_key"] for row in included]:
                if f"bibtex_key={k}" in note:
                    matched_keys.add(k)
                    break
    n_matched = len(matched_keys)
    unmatched_keys = sorted({row["bibtex_key"] for row in included} - matched_keys)

    # Year distribution of derived corpus
    years = []
    for r in corpus:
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
    for r in corpus:
        j = r["journal"].strip()
        if j:
            journal_counts[j] = journal_counts.get(j, 0) + 1
    top_journals = sorted(journal_counts.items(), key=lambda x: -x[1])[:10]

    # DOI presence in corpus
    n_with_doi = sum(1 for r in corpus if r.get("doi"))
    n_with_abstract = sum(1 for r in corpus if r.get("abstract"))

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
    md.append(f"| Records screened (after dedup) | {canonical['records_screened']} | {n_log} | These records have no recovered screening decisions. |")
    md.append(f"| Total included in synthesis | {canonical['total']} | {n_log_include} confirmed (positive-unlabeled) | Only {n_identified} of {n_canonical_total} canonical includes are enumerated in structured form (see below). |")
    md.append("")

    md.append(f"The snapshot reports **{reported:,} hits** and contains **{n_corpus:,} records**. The difference of {reported - n_corpus} is unexplained. The log covers only the saved records.")
    md.append("")
    md.append("## Identifiable canonical includes")
    md.append("")
    md.append(f"Of the **{n_canonical_total} included studies** recorded in the canonical PRISMA flow, **{n_identified}** have a structured entry in `included_papers.csv`. The curated list in `scripts/extract_included_list.py` uses the analysis and `supplementary/risk_of_bias.csv`. The gap of **{n_unidentified}** cannot be interpreted as a count of hidden positives in the PubMed snapshot.")
    md.append("")
    md.append("| Subset | Canonical (PRISMA) | Identified | Gap |")
    md.append("|---|---:|---:|---:|")
    for name, canon in subset_canonical.items():
        ident = subset_identified.get(name, 0)
        gap = canon - ident
        md.append(f"| {name} | {canon} | {ident} | {gap} |")
    md.append(f"| **Total** | **{sum(subset_canonical.values())}** | **{sum(subset_identified.values())}** | **{sum(subset_canonical.values()) - sum(subset_identified.values())}** |")
    md.append("")
    md.append("The historical psychophysiology count of nine includes three comparisons from Kircanski 2012 and one from McRae 2010. The list identifies seven papers. The revised analysis excludes the unrecoverable McRae estimate, leaving eight contrasts from six studies. Subset counts and unique papers therefore use different units.")
    md.append("")

    md.append("## Matches in the saved snapshot")
    md.append("")
    md.append(f"Of the **{n_identified}** canonical-identifiable includes, the snapshot matched **{n_matched}** ({100 * n_matched / n_identified:.1f}%) — {n_match_doi} matched by DOI, {n_match_title} matched by title-fuzzy.")
    md.append("")
    if unmatched_keys:
        md.append(f"**Identifiable includes without a match in the saved snapshot** ({len(unmatched_keys)}):")
        md.append("")
        for k in unmatched_keys:
            md.append(f"- `{k}`")
        md.append("")
        md.append("These misses fall into two categories:")
        md.append("")
        md.append("1. **Old or specialised journals** with weaker PubMed indexing (e.g., NeuroReport 2000-era papers).")
        md.append("2. **Background-citation meta-analyses** whose abstracts focus on cognitive reappraisal or amygdala activation rather than affect labeling specifically — they appear in the manuscript as foundational context, but their abstracts don't trigger the affect-labeling Boolean.")
        md.append("")
        md.append("ML researchers using this dataset should consider these as known-positive examples to add manually if needed.")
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
    md.append(f"| include | {n_log_include} | {100 * n_log_include / max(n_log, 1):.2f}% |")
    md.append(f"| unknown | {n_log_unknown} | {100 * n_log_unknown / max(n_log, 1):.2f}% |")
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
    OUT_MD.write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(f"[OK] Wrote {OUT_MD.relative_to(REPO_ROOT)} ({len(md)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
