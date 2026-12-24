# `data/searches/` — written search strategy

The written search strategy and its execution record.

## Year filter — the single most-asked question

> **No year filter was applied at the database level.**
>
> The [written protocol](../../prereg/PROSPERO_preregistration.md) §7 specified a search from inception and a repeat search within 14 days of manuscript submission. The reported window was **Q1–Q2 2026**. The record does not establish an exact final date or confirm a repeat search. Language exclusions were made at eligibility.
>
> For a new search, apply **no year filter** to follow the written strategy. If the interface requires an upper bound, record your choice. **30 June 2026** marks the end of the reported window. A publication cutoff cannot reconstruct which records were indexed when the search ran.
>
> Database coverage windows (each one is "from-inception through Q1–Q2 2026"):
>
> | Database | Coverage start |
> |---|---|
> | PubMed | 1966 |
> | PsycINFO | 1887 |
> | Web of Science Core Collection | 1900 |
> | Scopus | 1970 |
> | Cochrane Central | 1996 |
> | ClinicalTrials.gov | 2000 |
> | OSF Registries | 2014 |
> | PsyArXiv | 2017 |
> | bioRxiv | 2013 |

## What's here

| File | Description |
|------|-------------|
| [Search strategy](search_strategy.md) | Sources, shared Boolean query, reported time window and aggregate counts. |
| [Source inventory](search_strategy.csv) | Database, interface, coverage, date field, hits and notes. The CSV contains no query strings. |
| `PRISMA-S_checklist.md` | 16-item PRISMA-S checklist (reporting standard for SLR search strategies). |

## Source of truth

Section 7 of the written protocol gives the Boolean query. The protocol follows the PROSPERO template and was never submitted for registration.

## What is *not* here

The original raw search exports (the .ris / .ciw / .csv files exported from each database at search time) were not retained. The aggregate count of 1,842 records identified through database searching is in `prisma/prisma_counts.csv` and is reported as the canonical figure in the manuscript.

The [saved PubMed snapshot](../screening/derived_corpus.csv) is a separate retrieval from
10 May 2026. Its header reports 3,901 hits and 3,892 saved records. The difference of nine
is unexplained. See the [screening guide](../screening/README.md) before reusing these records.

## Re-running a database search

For a new search, preserve the exact query, interface, run date, filters and hit count for each source.

1. Open the database's interface.
2. Start with the [shared Boolean query](search_strategy.md#search-query-canonical). Record any changes needed for the interface.
3. **Apply no year filter** where supported.
4. Apply no language filter at this stage; language exclusion happens at eligibility.
5. Export results in the database's standard format.

For an optional live PubMed retrieval, set `NCBI_EMAIL` and run
`python scripts/build_derived_corpus.py` from the repository root. Successful full refreshes
write `work/derived_corpus.csv`. Capped samples write `work/derived_corpus.sample.csv`.
Neither replaces the checked-in snapshot. A later single-database count cannot establish
the missing source breakdown of the original five-database total.

## License

CC-BY-4.0 — see [`LICENSE-DATA`](../../LICENSE-DATA).
