# Screening records

The original review preserved [aggregate counts](../../prisma/prisma_counts.csv). One reviewer screened records. The paper-level log and reasons for individual exclusions are unavailable. The [written search strategy](../searches/search_strategy.md) documents the search window and eligibility criteria.

## Why 22 and not 100

The original flow reports 100 inclusions. [The curated list](included_papers.csv) identifies 22 papers by key and subset. The psychophysiology count includes nine historical contrasts from seven papers. The current analysis uses eight contrasts from six papers. Several contrasts come from one study. A gap between these totals cannot be converted to a count of missing labels.

| File | Meaning |
| --- | --- |
| [All references](all_references.csv) | Bibliography entries, curated inclusion flags and manuscript mention counts. A background citation need not be an included paper. |
| [PubMed snapshot](derived_corpus.csv) | Retrieval on 10 May 2026. The header reports 3,901 hits and 3,892 saved rows. Nine hits are unaccounted for. |
| [Reconstruction](derived_screening_log.csv) | One row per saved PMID. Thirteen DOI matches and one unique title match are marked `include`. The other 3,878 decisions are `unknown`. |
| [Schema](screening_log.schema.json) and [template](screening_log.template.csv) | Record format and example for new screening work. Replace the example with your own decisions. |

The reconstruction prioritizes exact DOI matches. Where DOI information is missing, the fallback requires a unique title-token Jaccard score of at least 0.85. Check the title match manually before reuse. The `screening_date` field in this file carries the snapshot date. It cannot recover the date of an original decision.

## Validation

From the repository root, run `python scripts/validate_screening_log.py`. This validates the example and the reconstructed rows. A separate, completed hand-coded log can be passed as a file path for reconciliation against the historical totals. A new search could have different totals.

[Quality report](../QUALITY_REPORT.md) · [Evaluation guidance](../../docs/for-ml-researchers.md) · [Reproduction](../../docs/reproducibility-guide.md) · [Data license](../../LICENSE-DATA)
