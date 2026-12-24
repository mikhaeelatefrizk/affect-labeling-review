# Screening records

The original review preserved [aggregate counts](../../prisma/prisma_counts.csv). One reviewer screened records. The paper-level log and reasons for individual exclusions are unavailable. The [written search strategy](../searches/search_strategy.md) documents the search window and eligibility criteria.

## Why 22 and not 100

The original flow reports 100 inclusions. [The curated list](included_papers.csv) identifies 22 papers by key and subset. The psychophysiology count includes nine historical contrasts from seven papers. The current analysis uses eight contrasts from six papers. Several contrasts come from one study. A gap between these totals cannot be converted to a count of missing labels.

| File | Meaning |
| --- | --- |
| [All references](all_references.csv) | Bibliography entries, curated inclusion flags and manuscript mention counts. A background citation need not be an included paper. |
| [PubMed snapshot](derived_corpus.csv) | Retrieval on 10 May 2026. The header reports 3,901 hits and 3,892 saved rows. Nine hits are unaccounted for. |
| [Reconstruction](derived_screening_log.csv) | One row per saved PMID. Thirteen DOI matches and one unique title match are marked `include`. The other 3,878 decisions are `unknown`. |
| [Match audit](match_audit.csv) | One row per curated paper, including the eight without a match. Compare publication details and review flags before reusing a link. |
| [Schema](screening_log.schema.json) and [template](screening_log.template.csv) | Record format and example for new screening work. Replace the example with your own decisions. |

The reconstruction prioritizes exact DOI matches. Where DOI information is missing, the fallback requires a unique title-token Jaccard score of at least 0.85. Check the title match manually before reuse. The `screening_date` field in this file carries the snapshot date. It cannot recover the date of an original decision.

## Check a link

1. Join `bibtex_key` to [included papers](included_papers.csv) or to `study_id` in
   [contrast sources](../../meta-analysis/contrast_sources.csv). A paper can contribute several contrasts.
2. Match a nonempty `snapshot_pmid` to `pmid` in the [saved snapshot](derived_corpus.csv).
   Read identifiers as strings. Empty PMIDs indicate unmatched papers. Never join on a blank value.
3. Compare `title`, `year` and `doi` to their `snapshot_` counterparts. The two sources keep
   their original values. For example, `plaisted2022` has year 2022 in the curated list and
   2021 in the snapshot. Neither field overwrites the other.

`snapshot_match` records the method. Divide `shared_title_tokens` by `union_title_tokens`
when the denominator is positive to reproduce the Jaccard score before rounding. The
[matcher](../../scripts/build_derived_screening_log.py) lowercases titles, extracts ASCII
letter sequences of at least three characters, removes its stop words and compares sets.
It stops for review if an exact DOI link points to one paper while the nonempty title
token set matches another curated paper exactly and differs from the DOI-linked title.

Multiple `review_flags` are separated by a vertical bar. An empty field means these
checks found no differences. Independent confirmation still requires reviewing the source.

| Flag | What to check |
| --- | --- |
| `title_only` | At least one DOI was missing. Check the authors and original publication. |
| `year_difference` or `year_missing` | Compare publication dates in both records. |
| `title_tokens_differ` | Inspect the two titles for substantive wording differences. |
| `unmatched` | The paper has no link under these matching rules. The cause is unknown. |

## Validation

From the repository root, run `python scripts/validate_screening_log.py` to check the example and reconstruction offline.

For two reviewers, [compare the original logs offline](../../docs/extending-the-corpus.md#compare-two-reviewers-offline)
after each has finished. Select the appropriate candidate file and stage. Use separate
reviewer codes, keep the original logs private and save any consensus in a new file.

For a new human review, use `python scripts/validate_screening_log.py reviewer.csv` to check
the submitted rows. To verify coverage of the saved PubMed records, use
`python scripts/validate_screening_log.py --corpus data/screening/derived_corpus.csv reviewer.csv`.
Each candidate must appear once with the same record ID and title. The historical totals mix
papers and contrasts and cannot serve as quotas for a new reviewer.
See [required fields and multiple logs](../../scripts/README.md#check-a-new-screening-pass).

[Quality report](../QUALITY_REPORT.md) · [Evaluation guidance](../../docs/for-ml-researchers.md) · [Reproduction](../../docs/reproducibility-guide.md) · [Data license](../../LICENSE-DATA)
