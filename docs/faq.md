# FAQ — frequently asked questions about the affect-labeling-review dataset

This page answers the questions readers most often ask after a first pass through the repository. Each answer is a direct pointer to the canonical source.

---

## 1) What year filter was applied to the database searches?

**None.** Per PROSPERO §7: *"From inception through the date of the final search; re-run within 14 days of manuscript submission."* The final search window was **Q1–Q2 2026**. No date or language restrictions were applied at any of the nine databases.

If you are re-running the searches, **apply no year filter** — or, if your interface requires an upper bound, cap at **30 June 2026** to match the original window. Records published after that date are out-of-scope for matching against the published inclusion labels.

Database coverage windows:

| Database | Coverage start |
|---|---|
| PubMed | 1966 |
| PsycINFO | 1887 |
| Web of Science Core Collection | 1900 |
| Scopus | 1970 |
| Cochrane Central | 1996 |
| ClinicalTrials.gov | 2000 |
| OSF Registries | 2014 |
| PsyArXiv | 2017 |
| bioRxiv | 2013 |

**Canonical source:** [`data/searches/search_strategy.md`](../data/searches/search_strategy.md) and [`prereg/PROSPERO_preregistration.md`](../prereg/PROSPERO_preregistration.md) §7.

---

## 2) Where is the full list of 100 included papers?

The original per-paper log is unavailable. The [screening guide](../data/screening/README.md) describes the 22 identifiable papers, the reference table and the limits of that reconstruction.

## 3) How do I label my own re-run corpus using your data?

Match the curated list by identifier and manually review ambiguous titles. Keep unmatched records unlabelled until a reviewer has assessed them. The [evaluation guide](for-ml-researchers.md) explains how to measure retrieval of identified matches without assuming an exclusion rate.

## 4) The published PRISMA flow says 1,842 records, but re-running the query today gives more. Why?

PubMed (and other databases) are living indices — new records continue to be added daily. The canonical **1,842** in `prisma/prisma_counts.csv` reflects the corpus state at the original search date in Q1–Q2 2026. Today's re-query will retrieve more records.

The drift is informational, not error, and is reported transparently in [`data/QUALITY_REPORT.md`](../data/QUALITY_REPORT.md). For ML training, the additional records are useful (more unlabelled candidates) rather than harmful.

---

## 5) Why was screening done by a single coder?

The written protocol described a two-reviewer scheme. One protocol-execution deviation is acknowledged in the manuscript (§2.1, §4.6): screening and data extraction were carried out by a single reviewer, so inter-rater agreement statistics (Cohen's κ) are unavailable.

If you re-screen the corpus with an independent coder, please publish the second screening pass as a separate, dated CSV (e.g., `screening_log__second_screen_2026.csv`) rather than overwriting the existing data — see [`docs/extending-the-corpus.md`](extending-the-corpus.md) for the workflow. Cohen's κ between the two passes can then be computed reproducibly.

---

## 6) What licenses apply?

- **Source code** (Python scripts, build scripts, CI): MIT — see [`LICENSE-CODE`](../LICENSE-CODE).
- **Manuscript and figures:** CC-BY-4.0 — see [`LICENSE-MANUSCRIPT`](../LICENSE-MANUSCRIPT).
- **Data files** (every CSV and BibTeX/JSON resource under `data/`, `prisma/`, `meta-analysis/`, `supplementary/`): CC-BY-4.0 — see [`LICENSE-DATA`](../LICENSE-DATA).

All three licenses permit research, teaching, and ML-training use including commercial, with attribution per [`CITATION.cff`](../CITATION.cff) at the repository root.

---

## 7) How do I cite this work?

> Wahba, M. A. R. (2026). *Putting feelings into words: A systematic review and meta-analysis of affect labeling* (v1.0.0). Zenodo. https://doi.org/10.5281/zenodo.20109595

`CITATION.cff` is machine-readable — Zotero, EndNote, and Mendeley all consume it directly.

---

## 8) Something's still unclear — how do I ask?

Open an issue on the repository: <https://github.com/mikhaeelatefrizk/affect-labeling-review/issues>. There are dedicated templates for data corrections, reproducibility problems, and errata in [`.github/ISSUE_TEMPLATE/`](../.github/ISSUE_TEMPLATE/). For substantive questions, public issues are preferred because the answer becomes a reference for future researchers reusing the dataset.
