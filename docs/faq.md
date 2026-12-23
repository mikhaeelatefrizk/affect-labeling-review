# FAQ — frequently asked questions about the affect-labeling-review dataset

This page answers the questions readers most often ask after a first pass through the repository. Each answer is a direct pointer to the canonical source.

---

## 1) What year filter was applied to the database searches?

**None.** The [written protocol](../prereg/PROSPERO_preregistration.md) §7 states *"From inception through the date of the final search; re-run within 14 days of manuscript submission."* The final search window was **Q1–Q2 2026**. No date or language restrictions were applied at any of the nine databases.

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

## 4) Why does the later PubMed search differ from the original count?

The 1,842 records in the historical flow combine five databases. The later search queried PubMed alone, reported 3,901 hits and saved 3,892 records. The reason for the nine-record difference is unknown. The [quality report](../data/QUALITY_REPORT.md) describes the two datasets. A fresh query can also change as the index changes.

---

## 5) Can I calculate reviewer agreement?

One reviewer screened the papers and extracted the data. The [written protocol](../prereg/README.md) proposed two reviewers. There is no second set of original decisions and the historical paper-level log is unavailable.

Two reviewers can independently screen the same records in a new exercise. Save each reviewer’s decisions separately before resolving disagreements. Any agreement statistic applies only to that new exercise. The reconstructed links cannot serve as a second reviewer. See the [screening workflow](extending-the-corpus.md).

---

## 6) What licenses apply?

- **Source code** (Python scripts, build scripts, CI): MIT — see [`LICENSE-CODE`](../LICENSE-CODE).
- **Manuscript and figures:** CC-BY-4.0 — see [`LICENSE-MANUSCRIPT`](../LICENSE-MANUSCRIPT).
- **Data files** (every CSV and BibTeX/JSON resource under `data/`, `prisma/`, `meta-analysis/`, `supplementary/`): CC-BY-4.0 — see [`LICENSE-DATA`](../LICENSE-DATA).

All three licenses permit research, teaching, and ML-training use including commercial, with attribution per [`CITATION.cff`](../CITATION.cff) at the repository root.

---

## 7) How do I cite this work?

Use [CITATION.cff](../CITATION.cff) for the [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449). Cite the Git commit as well if you use the corrected working copy. The [concept DOI](https://doi.org/10.5281/zenodo.20109595) identifies the work across archived versions.

---

## 8) Something's still unclear — how do I ask?

Open an issue on the repository: <https://github.com/mikhaeelatefrizk/affect-labeling-review/issues>. There are dedicated templates for data corrections, reproducibility problems, and errata in [`.github/ISSUE_TEMPLATE/`](../.github/ISSUE_TEMPLATE/). For substantive questions, public issues are preferred because the answer becomes a reference for future researchers reusing the dataset.
