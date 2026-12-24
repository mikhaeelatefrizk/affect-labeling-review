# `meta-analysis/`

The random-effects meta-analysis of peripheral psychophysiology — the single quantitative synthesis in the review.

**Working copy.** The [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449)
predates the revised [manuscript](../manuscript/manuscript.md) and the corrected
Tabibnia note in the effect-size CSV. The [extraction check](../docs/methodology-deep-dive.md#tabibnia-extraction-check)
explains why the saved numerical input remains unchanged.

## Contents

| File | What it is |
|---|---|
| [`check_intervals.py`](check_intervals.py) | [Recompute the interval table offline](#check-the-arithmetic-offline) with the Python standard library. |
| [`run_meta_analysis.py`](run_meta_analysis.py) | The analysis script. Pure Python (numpy, pandas, scipy, matplotlib). |
| [`extracted_effect_sizes.csv`](extracted_effect_sizes.csv) | The 8 effect sizes from 6 studies, with study identifier, year, lab, sample sizes, design, computed Hedges' *g*, standard error, variance, fixed-effect weight, and 95% CI. |
| [`leave_one_out.csv`](leave_one_out.csv) | Sensitivity analysis: pooled estimate (and 95% CI) when each contrast is dropped in turn. Ranges from −0.59 (omitting Fitzpatrick 2019) to −0.45 (omitting Kircanski 2012's reappraisal contrast), all sign-stable. |
| [`estimator_intervals_v1.csv`](estimator_intervals_v1.csv) | [Compare three variance estimators and confidence intervals](#compare-estimators-and-confidence-intervals) across 32 selections of contrasts and paired correlations. |
| [`source_sensitivity_v1.csv`](source_sensitivity_v1.csv) | [Check all 288 combinations](#check-source-sensitivity) of unresolved inputs, paired correlations, comparators and estimators. |
| [`study_influence_v1.csv`](study_influence_v1.csv) | [Remove each study in turn](#check-whole-study-influence) from the 36 fits with one comparison per study and check both the mean and its uncertainty. |
| [`results_summary.txt`](results_summary.txt) | Plain-text summary of the primary, UCLA-only, and other-laboratory pooled estimates plus heterogeneity statistics and Egger's test. |
| [`leave_one_study_out.csv`](leave_one_study_out.csv) | Omits each entire study in turn. Kircanski 2012 contributes three contrasts. |
| [`assumption_sensitivity.csv`](assumption_sensitivity.csv) | Keeps all six studies and varies the paired correlation and the choice of Kircanski comparison. |
| [`tabibnia_omission_v1.csv`](tabibnia_omission_v1.csv) | Compares each of those 16 fits with a refit that omits the unresolved Tabibnia extraction. |
| [`study_weights_v1.csv`](study_weights_v1.csv) | Shows how the six studies contribute to the primary and laboratory-group estimates, with their recorded bias assessments and snapshot matches. |

The [intercept test](../docs/methodology-deep-dive.md) uses the intercept standard error. The corrected exploratory *p* is .0052. The pooled model still treats shared comparisons as independent.

## Check source sensitivity

Three rows now carry `derivation=unresolved`. See the [source checks](../docs/methodology-deep-dive.md#source-sensitivity)
for the original reports and the missing information. Entries marked `extracted`
still carry the limitations described in their notes.

Choose a row in [source_sensitivity_v1.csv](source_sensitivity_v1.csv) by the
`tabibnia2008`, `niles2015` and `matejka2013` inclusion flags. Compare it with
all three included, holding `paired_r`, `kircanski_contrast` and `method` fixed.
Each setting uses one contrast per study. The columns `ci_lo/hi`, `hk_lo/hi`
and `mkh_lo/hi` are the normal, Knapp–Hartung and modified Knapp–Hartung 95%
confidence limits for the mean. All variance estimates and interval widths
are refitted for the retained studies. With only three studies the t intervals
have two degrees of freedom.

From the repository root, run the following with Python 3.9 or later.
It uses the standard library and the saved CSV files. It checks the arithmetic
of the supplied inputs. Checking the extraction itself requires the papers.

```sh
python -I -B meta-analysis/check_intervals.py --sources --influence
```

## Headline result

Random-effects meta-analysis (DerSimonian-Laird τ²) of *k* = 8 effect sizes from 6 studies on peripheral psychophysiological response (skin conductance, non-specific SCR frequency, heart rate):

- **Pooled Hedges' *g* = −0.49, 95% CI [−0.73, −0.26], *p* < .001**
- 95% prediction interval [−1.07, +0.08] **crosses zero** — a new study could plausibly observe an effect in either direction.
- *I*² = 36.2%; τ² = 0.040

The descriptive laboratory-group estimates each cover three studies.

- **UCLA Lieberman/Craske axis only:** *g* = **−0.74**, 95% CI [−1.02, −0.47], *k* = 5, *I*² = 0%
- **Other laboratories:** *g* = **−0.23**, 95% CI [−0.51, +0.05], *k* = 3, *I*² = 23.6%. The interval includes zero.

The 0.52 *g*-unit gap uses unrounded estimates. The [protocol](../prereg/PROSPERO_preregistration.md)
listed laboratory affiliation as a potential moderator. Primary I² was below its
threshold of more than 50%. The review did not fit the proposed three-level
model. Differences in design and outcomes also limit [interpretation](../docs/methodology-deep-dive.md).

## How much weight does each study carry?

The [weight audit](study_weights_v1.csv) describes the three existing fits.
It was added after the archived preprint. Select **one** `fit` at a time.
The six `primary` rows cover all studies. The three `UCLA` rows and three
`other_labs` rows show the same studies in their respective group fits.

| Check | Primary | UCLA | Other labs |
| --- | ---: | ---: | ---: |
| Share of weight from Kircanski’s three shared-arm contrasts | 32.1% | 64.8% | — |
| Share of weight from studies marked “Not assessed” | 36.7% | 0% | 76.9% |

Fitzpatrick and Matejka lack recorded risk-of-bias judgments. Neither has
been rated high or low. Filtering `bias_overall` to `Not assessed` and
summing `weight_percent` within each fit reproduces the second row.
Use `study_id` to look up the [source rows](contrast_sources.csv). The three
Kircanski rows already contribute to one study total per fit. Joining that
total back to every contrast before summing would triple its weight.
`snapshot_match` records the later PubMed linkage independently of bias
assessment. Unmatched and unassessed studies remain in the model.

For each fit, use its own `tau2` and the [contrast variances](extracted_effect_sizes.csv).
For contrast *i*, calculate `w_i = 1 / (var_g_i + tau2)`. The CSV's `w_fixed`
omits `tau2`. Let `W` be the sum of all `w_i` in that fit.

- `random_weight` sums `w_i` over the study's contrasts. `weight_percent`
  is `100 × random_weight / W`. These percentages sum to 100 within the fit.
- `g_contribution` sums `w_i × g_i / W` over the same contrasts. Add the
  signed contributions to recover the pooled *g*, allowing for 12-significant-digit
  rounding. To measure the change after removing a study, use the separate
  [whole-study refits](leave_one_study_out.csv).

The model still treats the three shared-arm comparisons as independent.
Weight reflects the model's precision assumptions. It does not measure
study quality, participant counts or the probability of bias.

## How to re-run

```bash
python meta-analysis/run_meta_analysis.py
```

Output includes the effect sizes, sensitivity tables, `results_summary.txt` and the forest and funnel plots in [`figures/`](../figures/). Figure bytes can vary by system.

To rebuild the crosswalk and weight audit from saved inputs, run
`python scripts/build_contrast_sources.py` from the repository root.
Use `python scripts/reproduce.py verify` to check all tables without
overwriting the saved files.

## Check the assumptions

Start with the `primary_reference` row of [assumption_sensitivity.csv](assumption_sensitivity.csv).
It repeats the original eight-contrast fit at `paired_r = 0.5`. The other 15 rows are
post hoc checks added after the archived preprint. All 16 rows keep the same six studies.

- Hold `kircanski_contrast` fixed to compare assumed within-person correlations of
  0, 0.25, 0.5 and 0.75. Fitzpatrick 2019 and Matejka 2013 use the same assumed
  correlation in each fit. The model multiplies their original sampling variances
  by `(1 − paired_r) / (1 − 0.5)`. Each contrast's Hedges’ *g* stays fixed.
  These correlations illustrate sensitivity. They were not measured here.
- Hold `paired_r` fixed to compare the eight-contrast `all_three` fit with the
  three six-contrast fits. Each named row retains that [exact comparison](contrast_sources.csv)
  from Kircanski 2012 and the five other studies. For example, at 0.5 the
  reappraisal row keeps reappraisal and drops distraction and exposure-only.
  The `all_three` fits still treat shared comparisons as independent.

Each row re-estimates the DerSimonian–Laird model. `g` is the pooled estimate,
`ci_lo` and `ci_hi` bound its normal 95% confidence interval, and `pi_lo` and
`pi_hi` bound the 95% prediction interval using Student’s *t* with
`contrasts − 2` degrees of freedom. `I2_percent` is on the 0–100 scale and
`tau2` is the estimated between-effect variance. The CSV uses 12 significant
digits. The checks do not estimate shared-arm covariance or fit a multilevel
model. Changing the comparator also changes the question being estimated.

## Check the influence of the unresolved extraction

**Post hoc check, version 1.** The [source check](../docs/methodology-deep-dive.md#tabibnia-extraction-check)
leaves the Tabibnia estimate unresolved. We specified the following comparison
before running this additional grid. The original review and the single
whole-study omission at `paired_r = 0.5` with all three comparisons already
existed. This check was never preregistered.

1. Use all 16 rows of the [existing grid](assumption_sensitivity.csv). Pair
   by `paired_r` and `kircanski_contrast`, keeping both fixed within each pair.
2. Remove only the single `study_id = tabibnia2008` row. Refit the same
   DerSimonian–Laird model, including its weights and heterogeneity estimate.
   Retain five studies. The contrast count goes from eight to seven for
   `all_three` and from six to five for each named comparison.
3. Report both pooled estimates and both bounds of the 95% confidence and
   prediction intervals for every pair. Use each fit’s own contrast count
   for the prediction interval. Count a bound equal to zero as including zero.

In the [paired table](tabibnia_omission_v1.csv), `full_` includes the extraction
and `without_` excludes it. Each `delta_` is **without minus full** for the
corresponding estimate or endpoint, calculated before rounding. The
`full_scenario` label describes only the existing fit. Every omission is
post hoc. The pairs reuse the same studies. They cannot resolve the source
discrepancy, estimate shared-arm covariance or justify selecting a preferred fit.

At the original settings, the pooled estimate shifts from −0.493 to −0.454,
in agreement with the [earlier omission](leave_one_study_out.csv). The 95%
prediction interval includes zero in 14 of 16 full fits and 15 of 16 refits.
Only the `all_three` fit at `paired_r = 0.25` changes status. Its upper bound
moves from −0.029 to +0.017. These counts describe overlapping scenarios
and cannot establish replication rates or probabilities.

## Compare estimators and confidence intervals

**Question.** Would the same studies give a different picture of precision
if the review used another estimate of between-study variation or another
interval for the mean? The [written protocol](../prereg/PROSPERO_preregistration.md)
listed REML and Paule–Mandel. The protocol was never submitted for registration.
This crossed analysis and its interval comparisons were added after the results
were known. The archived preprint and the original primary fit are unchanged.

[Open the complete table](estimator_intervals_v1.csv). Each row describes one
fit. The four fields `paired_r`, `kircanski_contrast`, `tabibnia` and `method`
together identify a row. Change one field at a time to see its effect.

- The four assumed correlations and four Kircanski choices match the
  [assumption checks](#check-the-assumptions). Kircanski reported
  [change between tests](../docs/methodology-deep-dive.md#what-the-kircanski-comparisons-measure).
  Changing the comparator changes the research question.
- `included` uses six studies. `omitted` removes the unresolved Tabibnia
  comparison, leaving five. The column `contrasts` counts effect estimates.
- For each selection we estimate between-effect variance `tau2` by
  DerSimonian–Laird (DL), restricted maximum likelihood (REML) and
  Paule–Mandel (PM). All three weight each estimate by
  `w = 1 / (sampling variance + tau2)`. The column `g` gives the weighted mean.
- `ci_lo` and `ci_hi` give the original normal approximation using
  `g ± 1.96 / √sum(w)`. These and the next two intervals are two-sided 95%
  **confidence intervals for the mean**. The prediction intervals in the
  other tables describe a different quantity.
- A single Kircanski comparison gives one estimate per study. In these rows
  `q` is the sum of the weighted squared residuals divided by `studies − 1`.
  The Hartung–Knapp interval (`hk_lo`, `hk_hi`) uses the 97.5th percentile
  of Student’s *t* with `studies − 1` degrees of freedom and standard error
  `√(q / sum(w))`. Modified Knapp–Hartung (`mkh_lo`, `mkh_hi`) puts a floor
  of one on *q*. It can be conservative.
- With `all_three`, the review counts a shared intervention group repeatedly.
  The 24 corresponding rows keep the original independence assumption for
  comparison. Their five *q* and *t*-interval fields are deliberately blank.
  No model here estimates shared-arm covariance.

**Worked example.** Select `paired_r = 0.5`, exposure-only, Tabibnia omitted,
and DL. The same five studies give *g* = −0.348 in all three intervals.
The normal interval is [−0.603, −0.094]. The Hartung–Knapp interval is
[−0.697, +0.001] and the modified interval is [−0.709, +0.012].
The interpretation of uncertainty depends on the interval method.

| One comparison per study | Fits | Normal includes zero | Hartung–Knapp includes zero | Modified includes zero |
| --- | ---: | ---: | ---: | ---: |
| Tabibnia included | 36 | 0 | 0 | 0 |
| Tabibnia omitted | 36 | 0 | 20 | 28 |

These counts use the unrounded limits, including equality with zero. The
table stores the estimates and interval limits to 12 decimal places.
The scenarios reuse data and cannot be
interpreted as independent tests or replication probabilities. No choice
resolves the source discrepancy or establishes that the outcomes are
interchangeable.

**Calculation details.** For PM the weighted residual sum equals the number
of contrasts minus one, with variance set to zero if the residual sum at
zero is already at or below that target. For REML the code compares the
restricted log likelihood at zero with the interior maxima bracketed by
the score on a grid. The tests check the resulting fits in differences
from a reference observation. The search is checked for this fixed dataset.
Reassess it if inputs change.

See [Veroniki et al. on variance estimators](https://doi.org/10.1002/jrsm.1164),
[Röver, Knapp and Friede, equations 9–11](https://doi.org/10.1186/s12874-015-0091-1)
and the [Cochrane Handbook, chapter 10](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10).

## Check whole-study influence

**How much can the uncertainty change when the mean barely moves?** The
[whole-study table](study_influence_v1.csv) pairs each six-study fit with
six refits, removing one study at a time. This is a post hoc check added
after the preprint. It leaves the original inputs and results intact.

1. Choose one `paired_r`, one `kircanski_contrast` and one `method` (DL,
   REML or PM). These identify a six-study fit in the
   [interval table](estimator_intervals_v1.csv) with Tabibnia included.
   Only the three named comparators enter this check. Using one contrast
   per study avoids counting Kircanski’s shared arm repeatedly.
2. Read the six rows for that setting. Each `omitted_study_id` links to
   [the publication and extracted contrast](contrast_sources.csv). The
   `full_` columns repeat the same six-study estimate. The `without_`
   columns report five studies after deleting the named study. Each
   study supplies one contrast, so the study and contrast counts agree.
3. Compare `full_g` with `without_g`. Their signed difference
   `delta_g = without_g − full_g` measures the shift in the pooled mean.
   A negative change means the refitted mean is more negative. Read the
   omitted study’s own *g* in [extracted_effect_sizes.csv](extracted_effect_sizes.csv).
4. Check both endpoints (`lo`, `hi`) for the normal (`ci`),
   Hartung–Knapp (`hk`) and modified Knapp–Hartung (`mkh`) 95% confidence
   intervals for the mean. Each refit re-estimates `tau2`, the weights,
   the mean and `q` as [defined above](#compare-estimators-and-confidence-intervals).
   The *t* intervals use five degrees of freedom before deletion and four
   after. These are different from the prediction intervals in the
   [Tabibnia check](#check-the-influence-of-the-unresolved-extraction).

**Worked example.** At `paired_r = 0.5`, exposure-only and DL, omitting
Matejka changes *g* from −0.4149 to −0.4160 (Δ = −0.0011). The modified
interval widens from [−0.760, −0.070] to [−0.886, +0.054]. With the same
starting fit, omitting Fitzpatrick moves the mean further (Δ = −0.1151),
but the modified interval still excludes zero [−0.877, −0.183].

| Study removed | Comparisons | Normal includes zero | Hartung–Knapp includes zero | Modified includes zero |
| --- | ---: | ---: | ---: | ---: |
| None, six-study reference | 36 | 0 | 0 | 0 |
| Kircanski | 36 | 0 | 36 | 36 |
| Tabibnia | 36 | 0 | 20 | 28 |
| Niles | 36 | 0 | 36 | 36 |
| Plaisted | 36 | 0 | 0 | 0 |
| Fitzpatrick | 36 | 0 | 0 | 0 |
| Matejka | 36 | 0 | 33 | 36 |

Each row of this summary covers four paired correlations × three
comparators × three estimators. An interval includes zero if its lower
limit is at most zero and its upper limit is at least zero. Removing
Kircanski leaves the same five studies for all three comparators. Each of
those 12 refits therefore appears against three different starting fits.
The 216 paired comparisons reuse data. The counts cannot establish
replication rates, rank study quality or justify choosing which studies
to exclude. Losing a study also changes precision and may change the mix
of outcomes. [Extraction uncertainty](../docs/methodology-deep-dive.md#tabibnia-extraction-check)
and the review’s assumptions still apply.

## Check the arithmetic offline

Copy [check_intervals.py](check_intervals.py), [extracted_effect_sizes.csv](extracted_effect_sizes.csv)
and [estimator_intervals_v1.csv](estimator_intervals_v1.csv) from the same revision into
one folder. In that folder run `python -I -B check_intervals.py` with Python 3.9 or newer.
You can also pass the directory containing both CSVs as the last argument. The checker
opens inputs read-only and needs no downloads or third-party packages.

The checker starts with *d*, allocation or sample counts and the design of each
contrast. It recalculates the correction and variance using the review’s assumptions.
It forms weighted residuals from pairwise differences and solves polynomial equations
for PM and REML. It integrates the Student distribution after a trigonometric
substitution for the two degrees of freedom used here. It imports no code from the
main analysis. It compares 744 numerical fields with absolute tolerance 10⁻¹² and
checks the keys, counts and five blank fields on shared-arm rows. Row order may vary.

To also check [study_influence_v1.csv](study_influence_v1.csv), put it in
the same folder and run `python -I -B check_intervals.py --influence`.
The checker removes each named study from the original contrasts, refits
all three estimators and verifies all 216 pairs, including the sign of
`delta_g` and the four study and contrast counts. The influence table
uses 11 decimal places to reduce platform-dependent rounding. The checker
allows 10⁻¹¹ absolute error for its 4,104 estimates, interval endpoints and
differences. Differences use unrounded means. The checker counts zero
inclusion before rounding and prints the counts by omitted study.

A mismatch stops the check with a nonzero exit status. Compare the revisions first.
This implementation is specific to the saved design and stops if its variance
equations require a different root search. The check cannot validate sampling
assumptions, ascertainment, source measurements or the original screening record.
A deliberate change to the set of studies calls for a new review of the design.

## How to add a new study

See [`docs/extending-the-corpus.md`](../docs/extending-the-corpus.md) §D.
Review the source joins, expected study and contrast counts, and audit
version before rebuilding with different studies.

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

Code (`run_meta_analysis.py` and `check_intervals.py`): MIT (see [`LICENSE-CODE`](../LICENSE-CODE)). Data files (`*.csv`, `*.txt`): CC-BY-4.0 (see [`LICENSE-DATA`](../LICENSE-DATA)).
