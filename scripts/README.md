# Review scripts

Run commands from the repository root using the [reproduction guide](../docs/reproducibility-guide.md). The default checks are offline.

| Script | Responsibility |
| --- | --- |
| [reproduce.py](reproduce.py) | Isolated verification, deliberate rebuilds and checksums. |
| [extract_included_list.py](extract_included_list.py) | Join the curated study keys and subsets to the bibliography. |
| [build_all_references.py](build_all_references.py) | Count manuscript mentions and annotate the reference table. A citation alone cannot establish inclusion. |
| [build_derived_screening_log.py](build_derived_screening_log.py) | Match the PubMed snapshot by DOI or unique title match when DOI information is missing. |
| [build_contrast_sources.py](build_contrast_sources.py) | Link the eight contrasts to their six publications, snapshot matches and recorded bias judgments. Reconstruct each study's [weight and contribution](../meta-analysis/study_weights_v1.csv) in the three reported fits. |
| [validate_screening_log.py](validate_screening_log.py) | Check the example, schema and reconstruction. For human screening, check the supplied decisions and optionally match them to a candidate list. |
| [build_quality_report.py](build_quality_report.py) | Reconcile the saved log against the offline join and build the [paper-level audit](../data/screening/match_audit.csv) and [quality report](../data/QUALITY_REPORT.md). |
| [build_derived_corpus.py](build_derived_corpus.py) | Optional live PubMed refresh into `work/`. Requires `NCBI_EMAIL`. |

The derived `screening_date` records the snapshot date. It does not identify when any reviewer made a decision.

## Check a new screening pass

[Compare two screening logs](../docs/extending-the-corpus.md#compare-two-reviewers-offline)
with [compare_screening.py](compare_screening.py) when you need the counts for
each pair of decisions and a list of records to revisit. The comparison uses
the same candidate records and a single stage. It never resolves a disagreement.
The [offline report reader](screening-reader.html) includes English and Arabic
examples. See [how to read the report](../docs/extending-the-corpus.md#read-the-report-offline).

[screening_worksheet.py](screening_worksheet.py) verifies the report against
the original three CSVs and exports unresolved cases for discussion. Keep
`compare_screening.py` alongside it. See the [worksheet guide](../docs/screening-worksheet.md).

The reader has no runtime dependencies beyond a modern browser. For development,
the reader tests use Node for the JSON checks. With Python Playwright and its
browsers available, run `python -B scripts/check_screening_reader.py --engine all` from the
repository root for the additional browser checks. Editing the embedded script
requires updating its SHA-256 digest in the page policy.

Keep one CSV per reviewer. Copy the [template](../data/screening/screening_log.template.csv) header
and replace the example. Use a new filename. The name `derived_screening_log.csv` is reserved
for the reconstruction. For each record retain its `record_id` and exact `title`. Enter a
reviewer code in `screener_id`, an ISO date in `screening_date`, a `decision_stage` and a
final `decision`. Supply a `synthesis_subset` for `include` or an `exclusion_reason` for
`exclude`. Give a reason in `notes` if you select `other`. See the [schema](../data/screening/screening_log.schema.json).

```sh
python scripts/validate_screening_log.py reviewer-a.csv
python scripts/validate_screening_log.py --corpus data/screening/derived_corpus.csv reviewer-a.csv reviewer-b.csv
```

The first command checks only the submitted rows. The second requires each log to cover
every candidate exactly once with matching IDs and titles. It compares PMIDs and DOIs when
present in both files. You can supply your own candidate CSV with just `record_id,title`
or include columns from the [saved corpus](../data/screening/derived_corpus.csv).
Keep decision columns out of the candidate file.

The historical totals mix papers and contrasts. The nine physiology entries came from
seven papers. These totals do not set quotas for a new review. Passing checks cannot
establish historical completeness, independent screening, agreement or correct judgments.
