# PRISMA-S Checklist

> Rethlefsen, M. L., Kirtley, S., Waffenschmidt, S., et al. (2021). PRISMA-S: An extension to the PRISMA statement for reporting literature searches in systematic reviews. *Systematic Reviews*, 10, 39. https://doi.org/10.1186/s13643-020-01542-z

PRISMA-S is the search-strategy reporting extension to PRISMA 2020. This checklist documents how each of the 16 PRISMA-S items is reported in the open-research package.

---

## Information Sources & Methods

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 1 | Database name | `data/searches/search_strategy.md` Information sources table; `prereg/PROSPERO_preregistration.md` §7 | PubMed, PsycINFO, Web of Science Core Collection, Scopus, Cochrane Central Register of Controlled Trials, ClinicalTrials.gov, OSF Registries, PsyArXiv, bioRxiv. |
| 2 | Multi-database searching | `data/searches/search_strategy.md`; `data/searches/search_strategy.csv` | Five primary databases searched independently then aggregated; per-database hit counts not preserved (combined total: 1,842). |
| 3 | Study registries | `data/searches/search_strategy.md` row 6 | ClinicalTrials.gov searched in addition to journal-indexing databases. |
| 4 | Online resources and browsing | `data/searches/search_strategy.md` rows 7–9 | OSF Registries, PsyArXiv, bioRxiv (preprint and registration browsing). |
| 5 | Citation searching | [Reference chaining](search_strategy.md#reference-chaining) and written protocol §7 | The nine list entries name ten anchor publications, including separate Hariri papers from 2000 and 2003. Forward and backward citation tracking yielded **47** records before deduplication. |
| 6 | Contacts | Not used | No expert contacts were used at the search stage. The review's reference list was verified against PubMed and journals of record, but no original-author correspondence was used to identify additional records. |
| 7 | Other methods | `manuscript/manuscript.md` §2.3 | None beyond the database + reference-chaining methods above. |

## Search Strategies

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 8 | Full search strategies | [Shared query](search_strategy.md#search-query-canonical) and written protocol §7 | The shared Boolean query is preserved. The original source exports are unavailable, so exact interface-specific execution cannot be checked. |
| 9 | Limits and restrictions | `data/searches/search_strategy.md`; `prereg/PROSPERO_preregistration.md` §7 | No date or language restrictions at the database level. Language exclusions made at eligibility (PROSPERO §25; manuscript §2.2). |
| 10 | Search filters | None used | No published methodological filters (e.g., Cochrane RCT filter) applied at the database level. Design eligibility enforced at title/abstract and full-text stages. |
| 11 | Prior work | Not applicable | No earlier version of this search strategy. The pilot work informed the construction of the eligibility criteria but did not produce a published prior search. |
| 12 | Updates | Working manuscript §2.3 and written protocol §7 | The protocol specified a repeat search within 14 days of submission. The record does not confirm execution. |
| 13 | Dates of searches | [Search dates](search_strategy.md#search-dates) and written protocol §7 | The reported window is Q1–Q2 2026. Exact final search dates are unavailable. The saved PubMed snapshot has its own date of 10 May 2026. |

## Peer Review

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 14 | Peer review | Not formally peer-reviewed | The search strategy was not peer-reviewed using a formal tool such as PRESS (Peer Review of Electronic Search Strategies). External peer review of the strategy is welcomed via repository issues. |

## Managing Records

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 15 | Total records | `prisma/prisma_counts.txt`; `prisma/prisma_counts.csv`; `figures/prisma_flow.png/.pdf` | 1,842 records from 5 primary databases + 47 from citation tracking = 1,889 records identified before deduplication. |
| 16 | Deduplication | `prisma/prisma_counts.csv` row "duplicates_removed" | 318 duplicates removed before screening; 1,571 unique records progressed to title/abstract screening. |

---

## Reproducibility note

Use the [saved PubMed records](../screening/derived_corpus.csv) to check the
[published reconstruction](../QUALITY_REPORT.md). An optional [live refresh](README.md#re-running-a-database-search)
requires `NCBI_EMAIL` and writes under `work/`, preserving the snapshot. Its count can
change in either direction. A PubMed-only run and the original five-database total have
different scopes.

---

This working checklist clarifies the historical search record and later refresh behavior.
[Zenodo](https://doi.org/10.5281/zenodo.20109595) identifies the archived versions of the work.
