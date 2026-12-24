# Extending the corpus

How to contribute back to the open-research package — by adding a second-coder pass, broadening the database coverage, or adding a study that should have been included. Welcomed as PRs and issues.

---

## A. Independent screening of the saved PubMed records

The original reviewer’s decisions are unavailable at the paper level. The reconstructed
log links papers to a later search. Its unknown records cannot be used as exclusions.
A new screen produces one set of human judgments. To estimate agreement, collect two
independent sets of decisions on the same records at the same stage, then compare them
before resolving disagreements. This measures agreement for the new exercise only.

### What to do

1. Clone the repo and locate [`data/screening/screening_log.template.csv`](../data/screening/screening_log.template.csv). It's a single-row template that defines the column shape.
2. Re-screen the 3,892 PubMed-derived records (in [`data/screening/derived_corpus.csv`](../data/screening/derived_corpus.csv)) against the eligibility criteria in [`prereg/PROSPERO_preregistration.md`](../prereg/PROSPERO_preregistration.md) §10–13.
3. Replace the example row. Keep a separate [CSV](../data/screening/screening_log.schema.json) for each reviewer, with one decision per record. Use a stable reviewer code.
4. Check each log against the exact file screened. For the saved PubMed snapshot, run
   `python scripts/validate_screening_log.py --corpus data/screening/derived_corpus.csv reviewer-a.csv reviewer-b.csv`.
   For one reviewer, omit the second filename. A pass checks coverage and row validity. It cannot establish independence or agreement.
5. Before contributing any CSV, remove personal or confidential information and check permission to share it. Use the [data correction form](https://github.com/mikhaeelatefrizk/affect-labeling-review/issues/new?template=data_correction.yml) for questions about the data.

### Schema fields you must populate

- `record_id` — match the existing `record_id` from `derived_corpus.csv` (this is how the join happens).
- `title` — copy the candidate title exactly. The validator also compares PMIDs and DOIs when both files supply them.
- `decision` — `include` or `exclude` for the recorded stage.
- `decision_stage` — `title_abstract`, `full_text` or `combined`.
- `screener_id` — use a reviewer code such as `reader-A`. The example and reconstruction codes are reserved.
- `screening_date` — ISO date.
- `exclusion_reason` — if `decision = exclude`, pick from the codebook ([`data/exclusion_reason_codebook.md`](../data/exclusion_reason_codebook.md)).
- `synthesis_subset` — required for `include`. Use a [listed subset](../data/exclusion_reason_codebook.md#inclusion-side-note).
- `notes` — required when the exclusion reason is `other`. Optional otherwise.

### Reporting agreement

Keep the two dated logs separate. Record each reviewer’s identity using a stable code.
Match the logs by record ID and check that each ID refers to the same citation. Report
coverage, missing decisions and the complete decision table before any agreement
statistic. Do not compare one human log against the reconstructed matches as if the
matches were a second reviewer’s judgments.

### Compare two reviewers offline

Run this **after both reviewers have saved their original decisions**. Use a candidate
CSV with `record_id,title` and any other citation columns from the saved corpus. Keep
decisions out of that file. Choose one stage and one reviewer code per log. For a
full-text comparison, supply the candidates sent to full-text review.

```sh
python -I -B -S scripts/compare_screening.py --corpus candidates.csv --stage title_abstract reviewer-a.csv reviewer-b.csv --output comparison.json
```

The [comparison script](../scripts/compare_screening.py) uses the Python 3.11 standard
library. Omit `--output` for counts only. The optional private JSON report stores
input SHA-256 checksums, the table and the IDs, decisions and codes of flagged records.
It omits titles, reviewer identifiers and free text. Use a new filename every time.

Read the table with A down the rows and B across the columns. The denominator is
**comparable candidate records**. The two diagonal cells count the same include or
exclude choice. Two reviewers may still disagree on the subset, exclusion reason
or explanation for `other`. These flags can overlap with a shared DOI warning.

- **Exit 0** means every candidate could be compared. Check the flagged records even
  when coverage is complete. A DOI shared by multiple IDs prompts review. Each ID
  retains its own row, so these counts cannot establish the number of distinct studies.
- **Exit 1** means coverage is incomplete. Inspect the report for missing or extra IDs,
  an incompatible stage, conflicting citations or a PMID reassigned across IDs. These
  records stay out of the table. Titles must match exactly. Check year, authors, journal,
  abstract, PMID and DOI whenever supplied in multiple files. Only DOI ignores case.
- **Exit 2** means invalid input or a file error. Check the header, final decisions,
  dates, distinct reviewer codes, repeated IDs or PMIDs and the destination filename.

### Read the report offline

Save [screening-reader.html](../scripts/screening-reader.html) to your computer. On
GitHub, use **Download raw file**. Open the saved file in a current browser. You
can disconnect from the internet. Select **العربية** to switch to Arabic.
The examples use fictional records and have no bearing on the archived study.

1. Start with **Missing decisions**. Only six of eight records enter the table.
   Filter by **Missing from B** and then **Different stage in B** to see why.
2. Choose **All records paired**. Even with both decisions available for every
   record, the readers agree on five of eight. Inspect differences in groups
   and reasons separately from opposite decisions.
3. Choose **Open a local report** and select the `comparison.json` created above.
   The reader accepts `screening-comparison-v1` JSON, up to 8 MiB and 50,000
   flagged records. Larger reports remain available to inspect as JSON.
4. Search by record ID, filter by issue and check both votes against the source
   logs. The display shows up to 25 matching records per page. Printing captures
   the current page and filter. Switch to a fictional example to clear the report.

The reader checks counts, table entries and flags for consistency. Input fingerprints
come from the report. Compare them with checksums of the original CSV files if you
need to establish which files were used. The page cannot authenticate a report or
establish independent review. Its script uses no network or browser storage.

[Create a private discussion worksheet](screening-worksheet.md) to keep one row
per flagged record with both votes and their source fingerprints. Missing votes
and records outside the candidate list need a coverage check before discussion.

Keep the originals and report private. Check each flagged ID against the source,
then record any agreed decision, rationale and date in a separate file. The tool
cannot verify reviewer independence, recover historical decisions or settle disagreements.

### What you'll be cited for

The screening-log file you contribute will be co-authored on any future paper that uses the resulting κ statistic, with a contributor entry in `CITATION.cff`. Master's-thesis-level effort = master's-thesis-level acknowledgement.

---

## B. Broadening database coverage beyond PubMed

The saved PubMed snapshot contains 3,892 candidates. The original five-database search
reported 1,842 records and its exports are unavailable. Treat a new multi-database search
as a separate collection. Record source, date, query and counts before deduplication.

### Re-running the PubMed derivation first

If you want a fresh PubMed corpus to merge against, run `scripts/build_derived_corpus.py`. It requires `NCBI_EMAIL` to be set (the contact address NCBI asks for on every E-utilities call — the script refuses to start without it) and optionally `NCBI_API_KEY` for a higher rate limit:

```bash
export NCBI_EMAIL=you@example.org
export NCBI_API_KEY=your_key_here     # optional
python scripts/build_derived_corpus.py
# Review work/derived_corpus.csv separately before adopting a new snapshot.
```

### What to do

1. Start with the [written query](../data/searches/search_strategy.md#search-query-canonical) and document adaptations for each database you can access.
2. Export results as RIS / .ciw / CSV / BibTeX as appropriate.
3. Convert to the `derived_corpus.csv` schema (columns: `record_id`, `pmid`, `doi`, `title`, `abstract`, `year`, `authors`, `journal`, `source_database`).
4. Set `source_database` to one of: `psycinfo`, `web_of_science`, `scopus`, `cochrane_central`.
5. Save as `data/screening/<database>_corpus.csv` (e.g., `psycinfo_corpus.csv`).
6. Open a PR.

### What gets added

- The new database CSV is committed.
- A new `scripts/merge_corpora.py` (will be added on first such PR) will combine the database CSVs into `data/screening/multi_database_corpus.csv` and de-duplicate by DOI / title fuzzy match.
- The QUALITY_REPORT will gain per-database hit counts and overlap statistics.

---

## C. Adding a study that should be in `included_papers.csv`

Twenty-two papers have structured inclusion records. The original screening log is unavailable.

If you can substantiate another inclusion, open a [data correction issue](https://github.com/mikhaeelatefrizk/affect-labeling-review/issues/new?template=data_correction.yml) with the following evidence.

- The paper's DOI
- The manuscript section where the paper is cited
- The evidence for inclusion and your proposed [subset code](../data/exclusion_reason_codebook.md#inclusion-side-note)

A manuscript citation alone cannot establish inclusion. The historical tally of 100
mixes papers and contrasts. The number of distinct included papers remains unknown.
Document any supported correction to the curated list in [its source](../scripts/extract_included_list.py)
and retain the original historical counts.

---

## D. Adding a new effect size to the meta-analysis

If a new study meets the meta-analytic eligibility criteria (peripheral physiology outcome; affect-labelling vs. control comparison; sufficient statistics for *g* extraction), you can add it.

### What to do

1. Check the source publication, document the comparison and record how each input was extracted.
2. Add the publication to `references.bib` and the curated list in `scripts/extract_included_list.py` if needed. Reuse the same `study_id` for contrasts from one paper.
3. Add the contrast to `studies` in `meta-analysis/run_meta_analysis.py`. Include the sample sizes, design, effect and limitations. Identify any shared arms.
4. Check the matching row in `supplementary/risk_of_bias.csv` and its exact label in `BIAS_LABELS` in `scripts/build_contrast_sources.py`. Preserve pending assessments as such.
5. Run `python scripts/reproduce.py build` on a separate branch. Review the [contrast links](../meta-analysis/README.md#trace-a-contrast), numerical changes, figures, manuscript and tests. Keep the historical PRISMA counts intact when adding later evidence.
6. Document the revised search and screening separately, update the expected coverage checks after review and run the [verification commands](reproducibility-guide.md). Submit the evidence and changes together for review.

This will change the headline pooled *g* and the heterogeneity metrics. The maintainer will review the inclusion judgment carefully (these are substantive scientific changes, not tooling changes).

---

## E. Translating the manuscript or PROSPERO into another language

The PROSPERO §25 limitation is that non-English papers were excluded if no translated full text was available. A translation of the *manuscript* into another language would substantially broaden access for non-English-speaking researchers.

Open a [data] issue describing your proposed translation (target language, scope: manuscript only or full package, your translation credentials). The maintainer can advise on file naming and licensing. Translations remain under CC-BY-4.0.

---

## F. Adding new analyses

The package is designed to be extended:

- **Bayesian random-effects.** A natural extension. The data are in `meta-analysis/extracted_effect_sizes.csv`; a `scripts/bayesian_meta_analysis.py` would be a welcome addition.
- **Coordinate-based ALE meta-analysis** of the neuroimaging subset. Would require supplementing with peak coordinates from each fMRI paper.
- **Multi-level random-effects** to formally model within-study dependence (Kircanski 2012's three contrasts). Currently treated as independent in the headline analysis; sensitivity should be checked.
- **Prediction-interval-driven sample-size calculation** for a planned multi-site replication.

Each of these would warrant a sibling script under `scripts/` and a corresponding section in the manuscript.

---

## License for contributed content

By opening a PR you agree that your contribution is licensed under the same terms as the rest of the repository: source code under MIT, narrative content under CC-BY-4.0, data under CC-BY-4.0. See `LICENSE-CODE`, `LICENSE-MANUSCRIPT`, `LICENSE-DATA`.

---

This working guide includes screening checks added after [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449).
