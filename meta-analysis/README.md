# `meta-analysis/`

The random-effects meta-analysis of peripheral psychophysiology — the single quantitative synthesis in the review.

## Contents

| File | What it is |
|---|---|
| [`run_meta_analysis.py`](run_meta_analysis.py) | The analysis script. Pure Python (numpy, pandas, scipy, matplotlib). |
| [`extracted_effect_sizes.csv`](extracted_effect_sizes.csv) | The 8 effect sizes from 6 studies, with study identifier, year, lab, sample sizes, design, computed Hedges' *g*, standard error, variance, fixed-effect weight, and 95% CI. |
| [`leave_one_out.csv`](leave_one_out.csv) | Sensitivity analysis: pooled estimate (and 95% CI) when each contrast is dropped in turn. Ranges from −0.59 (omitting Fitzpatrick 2019) to −0.45 (omitting Kircanski 2012's reappraisal contrast), all sign-stable. |
| [`results_summary.txt`](results_summary.txt) | Plain-text summary of the primary, UCLA-only, and independent-only pooled estimates plus heterogeneity statistics and Egger's test. |
| [`leave_one_study_out.csv`](leave_one_study_out.csv) | Omits each entire study in turn. Kircanski 2012 contributes three contrasts. |

The [intercept test](../docs/methodology-deep-dive.md) uses the intercept standard error. The corrected exploratory *p* is .0052. The pooled model still treats shared comparisons as independent.

## Headline result

Random-effects meta-analysis (DerSimonian-Laird τ²) of *k* = 8 effect sizes from 6 studies on peripheral psychophysiological response (skin conductance, non-specific SCR frequency, heart rate):

- **Pooled Hedges' *g* = −0.49, 95% CI [−0.73, −0.26], *p* < .001**
- 95% prediction interval [−1.07, +0.08] **crosses zero** — a new study could plausibly observe an effect in either direction.
- *I*² = 36.2%; τ² = 0.040

Pre-specified lab-stratified moderator analysis:

- **UCLA Lieberman/Craske axis only:** *g* = **−0.74**, 95% CI [−1.02, −0.47], *k* = 5, *I*² = 0%
- **Independent laboratories only:** *g* = **−0.23**, 95% CI [−0.51, +0.05], *k* = 3, *I*² = 23.6% — non-significant; CI crosses zero

The 0.52 g-unit gap between strata is the single most informative result in the review. See [`docs/methodology-deep-dive.md`](../docs/methodology-deep-dive.md) for the full reasoning behind the lab-stratified analysis.

## How to re-run

```bash
python meta-analysis/run_meta_analysis.py
```

Output: regenerates the three CSVs and `results_summary.txt`, plus the forest and funnel plots in [`figures/`](../figures/). Figure bytes can vary by system.

## How to add a new study

See [`docs/extending-the-corpus.md`](../docs/extending-the-corpus.md) §D. In short: add a row to the `studies = [...]` list at the top of `run_meta_analysis.py`, re-run.

## Trace a contrast

[contrast_sources.csv](contrast_sources.csv) contains one row for each pooled contrast.
The existing effect-size file keeps its original columns. Join on the complete text of
`study`, including the comparison in parentheses. Use `study_id` to group rows by paper.
Three Kircanski rows share one study and intervention arm. Counting each as a separate
study would overstate the number of independent studies.

From the repository root, this example adds source information without dropping unmatched
papers or multiplying effect rows.

```python
import pandas as pd

effects = pd.read_csv("meta-analysis/extracted_effect_sizes.csv")
links = pd.read_csv("meta-analysis/contrast_sources.csv", dtype=str, keep_default_na=False)
joined = effects.merge(links, on="study", validate="one_to_one", how="outer", indicator=True,
                       suffixes=("", "_source"))
assert joined["_merge"].eq("both").all()
assert joined["year"].astype(str).eq(joined["year_source"]).all()
print(joined[["study_id", "study", "g", "snapshot_match", "bias_overall"]])
```

| Field | Where to check it |
| --- | --- |
| `study_id` | The `bibtex_key` in [included papers](../data/screening/included_papers.csv), the key in [references.bib](../references.bib) and `omitted` in [study omissions](leave_one_study_out.csv). |
| `contrasts_in_study` | The number of effect rows removed together when that study is omitted. |
| `title`, `year`, `doi` | The curated publication record. A blank DOI remains blank even when a title match supplies a PMID. |
| `snapshot_date`, `snapshot_pmid`, `snapshot_match` | The later [PubMed reconstruction](../data/screening/derived_screening_log.csv). The date identifies the snapshot. Four papers matched by DOI. Matejka 2013 matched on title tokens and merits manual review. Tabibnia 2008 was unmatched and has a blank snapshot PMID. |
| `bias_study`, `bias_overall` | Exact row label and overall judgment in [risk_of_bias.csv](../supplementary/risk_of_bias.csv). Fitzpatrick 2019 and Matejka 2013 remain unassessed. |

The curated physiology subset includes McRae 2010, which contributes no contrast to the
current model. The [analysis source](run_meta_analysis.py) explains why. The table records
the review's own links and cannot establish the accuracy of the original extractions.

## Relationship to the rest of the package

The 8 effect sizes here come from 6 unique studies, all of which appear in [`data/screening/included_papers.csv`](../data/screening/included_papers.csv) under `subset = psychophysiology_meta_analysis`. The risk-of-bias judgments for these studies are in [`supplementary/risk_of_bias.csv`](../supplementary/risk_of_bias.csv) and explained in [`supplementary/risk_of_bias_explanation.md`](../supplementary/risk_of_bias_explanation.md).

## License

Code (`run_meta_analysis.py`): MIT (see [`LICENSE-CODE`](../LICENSE-CODE)). Data files (`*.csv`, `*.txt`): CC-BY-4.0 (see [`LICENSE-DATA`](../LICENSE-DATA)).
