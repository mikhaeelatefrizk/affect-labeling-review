# `prereg/`

The written protocol for the systematic review and meta-analysis.

## Contents

- [`PROSPERO_preregistration.md`](PROSPERO_preregistration.md) — full PROSPERO-compatible structured protocol in CRD-template format. 30 sections covering review questions, eligibility criteria, search strategy, selection process, extraction template, risk-of-bias methods, synthesis methods, dissemination plans, and final-report identifiers.

## Status

This is a corrected working copy. The author used the PROSPERO template and **never submitted the protocol to PROSPERO**. The document includes updates made after completion. The [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449) preserves the earlier wording. The filename remains unchanged so existing links continue to work.

## Comparing the plan with execution

- Sections 19 and 20 proposed two reviewers. One person screened and extracted the data. The original paper-level decisions are unavailable, so the original review has no inter-rater agreement estimate.
- Section 22 proposed a three-level model with laboratory clustering. The [implemented analysis](../meta-analysis/run_meta_analysis.py) treats the eight contrasts as independent and reports descriptive estimates by laboratory group. The primary I² was below the proposed moderator threshold.
- The [whole-study omissions](../meta-analysis/leave_one_study_out.csv) and [assumption checks](../meta-analysis/README.md#check-the-assumptions) are post hoc additions. They leave the proposed methods in the protocol intact.

## How this file relates to the rest of the package

| Written protocol section | Corresponding record or implementation |
|---|---|
| §6 Review questions | Manuscript §1 (final paragraph) |
| §7 Searches | [`data/searches/search_strategy.md`](../data/searches/search_strategy.md) |
| §10–13 Eligibility | [`data/exclusion_reason_codebook.md`](../data/exclusion_reason_codebook.md), Manuscript §2.2 |
| §15 Main outcome | Manuscript §3.3, [`meta-analysis/results_summary.txt`](../meta-analysis/results_summary.txt) |
| §19 Selection process | [`prisma/prisma_counts.csv`](../prisma/prisma_counts.csv) (aggregate); [`data/screening/derived_screening_log.csv`](../data/screening/derived_screening_log.csv) (derived per-record) |
| §21 Risk of bias | [`supplementary/risk_of_bias.csv`](../supplementary/risk_of_bias.csv) + [`supplementary/risk_of_bias_explanation.md`](../supplementary/risk_of_bias_explanation.md) |
| §22 Synthesis methods | [`meta-analysis/run_meta_analysis.py`](../meta-analysis/run_meta_analysis.py) |

## License

CC-BY-4.0. See [`LICENSE-MANUSCRIPT`](../LICENSE-MANUSCRIPT).
