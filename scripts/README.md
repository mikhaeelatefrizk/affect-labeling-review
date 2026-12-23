# Review scripts

Run commands from the repository root using the [reproduction guide](../docs/reproducibility-guide.md). The default checks are offline.

| Script | Responsibility |
| --- | --- |
| [reproduce.py](reproduce.py) | Isolated verification, deliberate rebuilds and checksums. |
| [extract_included_list.py](extract_included_list.py) | Join the curated study keys and subsets to the bibliography. |
| [build_all_references.py](build_all_references.py) | Count manuscript mentions and annotate the reference table. A citation alone cannot establish inclusion. |
| [build_derived_screening_log.py](build_derived_screening_log.py) | Match the PubMed snapshot by DOI or unique title match when DOI information is missing. |
| [build_contrast_sources.py](build_contrast_sources.py) | Link the eight contrasts to their six publications, snapshot matches and recorded bias judgments. Reconstruct each study's [weight and contribution](../meta-analysis/study_weights_v1.csv) in the three reported fits. |
| [validate_screening_log.py](validate_screening_log.py) | Check the example, schema and reconstruction. Pass a completed hand-coded CSV as an argument for separate validation against the historical counts. |
| [build_quality_report.py](build_quality_report.py) | Reconcile the saved log against the offline join and build the [paper-level audit](../data/screening/match_audit.csv) and [quality report](../data/QUALITY_REPORT.md). |
| [build_derived_corpus.py](build_derived_corpus.py) | Optional live PubMed refresh into `work/`. Requires `NCBI_EMAIL`. |

The derived `screening_date` records the snapshot date. It does not identify when any reviewer made a decision.
