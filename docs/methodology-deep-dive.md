# Methodology deep-dive

**Corrected working copy.** The [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449) predates these revisions. For the current analysis, record the Git commit alongside the archive citation.

---

## Why Hedges' *g* and not Cohen's *d*?

The analysis uses the small-sample approximation *J* = 1 − 3/(4·*df* − 1) and computes Hedges’ *g* = *J* × *d*. The [analysis code](../meta-analysis/run_meta_analysis.py) uses *df* = *n*₁ + *n*₂ − 2 for independent groups and *df* = *n* − 1 for paired designs. Table 1 in the [working manuscript](../manuscript/manuscript.md) rounds each computed *g* directly to two decimal places.

References: Hedges (1981); Borenstein, Hedges, Higgins, & Rothstein (2009).

### What the Kircanski comparisons measure

In [Kircanski, Lieberman and Craske (2012)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4721564/), the SCR analysis on p. 1089 compares **change from the immediate posttest to the one-week posttest**. The model adjusts for baseline skin conductance and steps completed at each test. The raw one-week summaries in the paper’s Table 1 cannot reproduce these adjusted comparisons.

The authors report *d* magnitudes of 0.85 against reappraisal, 0.74 against distraction and 0.64 against exposure alone. The review assigns a negative sign to lower arousal and applies *J* to obtain the Hedges’ *g* values in the review’s Table 1. Its variance calculation approximates a between-group comparison using 22 assignments per arm. The exact SCR analysis counts and standardizer are unconfirmed. All three comparisons use the same labeling group.

### Tabibnia extraction check

In [Experiment 2 of Tabibnia, Lieberman and Craske (2008)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4727455/), the authors give the group assignments on p. 312 under *Participants*. Of 48 participants, 17 were assigned to unrelated negative labels, 15 to exposure only and 16 to neutral labels. These are allocation counts. The authors state that the skin conductance response (SCR) analyses adjusted for gender.

On p. 313 under *Results, SCR*, the authors report *t*(32) = 2.61 for the Day 8 comparison of unrelated negative labels with exposure only for previously exposed pictures. The report does not specify enough detail to reconstruct the exact pairwise test or its analysis sample.

As a check on the [saved extraction](../meta-analysis/extracted_effect_sizes.csv), applying an unadjusted independent-groups conversion to the allocation counts and displayed *t* gives the following values in the review’s direction.

- *df* = 17 + 15 − 2 = 30, compared with 32 in the report.
- *d* = −2.61 × √(1/17 + 1/15) ≈ −0.924582, which rounds to −0.925 at three decimals. The stored input is −0.923.

The displayed *t* has only two decimals. Rounding could explain the small difference in *d* but cannot explain the degrees of freedom. The unrounded statistic and the reason for the discrepancy remain unresolved. The calculation above cannot verify the original test or the stored effect size. The working copy retains *d* = −0.923 and the same model outputs.

---

## Why DerSimonian-Laird τ²?

The written protocol proposed DerSimonian–Laird for the primary analysis. The saved code implements this estimator. The [estimator comparison](../meta-analysis/README.md#compare-estimators-and-confidence-intervals) now reports the proposed restricted maximum likelihood and Paule–Mandel checks. The combinations with alternative correlations, study omissions and interval methods are post hoc.

The [model](../meta-analysis/run_meta_analysis.py) calculates Cochran’s *Q* with inverse sampling-variance weights and derives I² from *Q* and the number of contrasts. The estimate of τ² enters the random-effects weights and the prediction interval.

### Intercept correction and influence

The regression uses *g* divided by its standard error as the response and inverse standard error as the predictor. [SciPy’s linregress documentation](https://docs.scipy.org/doc/scipy-1.11.4/reference/generated/scipy.stats.linregress.html) identifies `pvalue` as the slope test. The earlier report incorrectly associated that value (.047) with the intercept. Dividing the intercept by `intercept_stderr` gives *t*(6) = −4.280 and a nominal two-sided *p* = .0052.

The [Cochrane Handbook, chapter 13](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-13) cautions against this test for standardized mean differences and generally advises at least ten studies. The result is retained to document the correction. It cannot establish publication bias.

The [whole-study sensitivity table](../meta-analysis/leave_one_study_out.csv) removes every comparison with the same study ID. Dropping Kircanski 2012 removes three rows. The resulting estimate is −0.388. This is a post hoc influence check. The main model still assumes independent contrasts.

The [post hoc assumption checks](../meta-analysis/README.md#check-the-assumptions) keep all six studies and vary the within-person correlation and the choice of shared-arm comparison. They do not estimate the covariance among the three comparisons.

---

## Why a 95% prediction interval, not just a 95% CI?

The 95% CI quantifies uncertainty about the *pooled* effect across the studies in the meta-analysis. The 95% prediction interval (PI) quantifies uncertainty about the *next* study's true effect under the random-effects model. The PI is wider because it adds τ² to the variance.

When the headline finding is a pooled *g* = −0.49 (95% CI [−0.73, −0.26]) but a 95% PI of [−1.07, +0.08] **crossing zero**, this is the single most informative summary in the manuscript. It says: yes, the average study shows a labelling-induced reduction, but a new study from a new lab with a new sample is genuinely uncertain in direction.

References: Higgins, Thompson, & Spiegelhalter (2009); Riley, Higgins, & Deeks (2011).

---

<a id="why-a-lab-stratified-moderator-analysis"></a>

## Why report separate estimates by laboratory group?

The [weight audit](../meta-analysis/README.md#how-much-weight-does-each-study-carry)
shows the concentration in the quantitative evidence. One study, Kircanski 2012,
accounts for 64.8% of the weight in the UCLA fit. In the other group, two
studies without risk-of-bias assessments account for 76.9% of the weight.

The [written protocol](../prereg/PROSPERO_preregistration.md) listed laboratory affiliation as a moderator and proposed a three-level model with laboratory clustering. The primary I² of 36.2% fell below the stated threshold of more than 50% for moderator analyses. The working analysis presents descriptive estimates by laboratory group and does not fit the proposed three-level model.

The [contrast links](../meta-analysis/contrast_sources.csv) identify **three studies in each group**. The UCLA group contributed five contrasts, including three with a shared Kircanski intervention arm. The other group contributed three contrasts. The gap of 0.52 *g* units comes from the unrounded estimates. Differences in designs and outcomes prevent attribution of this gap to the laboratory alone.

---

## Why three independent risk-of-bias tools?

The body of work mixes:

- **RCTs** (Kircanski 2012, Tabibnia 2008, Niles 2015, Plaisted 2022) — RoB 2 is the current gold standard.
- **Non-randomised intervention studies** (Burklund 2024 PTSD pilot) — ROBINS-I is the appropriate tool.
- **Within-subjects fMRI / behavioural studies** with no formal randomisation — neither RoB 2 nor ROBINS-I fits cleanly. We used an adapted NRSI checklist focused on order/fatigue confounding, measurement, and reporting.
- **Coordinate-based / image-based meta-analyses** (Costafreda 2008, Brooks 2017, Buhle 2014, Berboth 2021) — only the measurement and reporting domains are meaningfully assessable; the others marked N/A.

The trade-off: a single tool would give cleaner machine-readability but would fail to capture the actual sources of bias in this heterogeneous literature.

---

## Why GRADE narrative rather than tabulated?

GRADE involves rating each outcome on five domains (risk of bias, inconsistency, indirectness, imprecision, publication bias) plus three upgrade factors (large effect, dose-response, all plausible confounding works against effect). With a single primary outcome and small-k meta-analysis, the formal tabulation would inflate apparent rigour without adding information beyond the narrative discussion. The manuscript's §4.1 and §4.2 summarise the body-of-evidence judgments in prose.

A formal tabulated GRADE rating could be added in a future revision; this would be a welcome contribution.

---

## Why "single-coder" instead of "second coder"?

The written protocol called for two independent reviewers (Section 19 of [`prereg/PROSPERO_preregistration.md`](../prereg/PROSPERO_preregistration.md)). In execution, screening and extraction were carried out by a single reviewer.

The manuscript and [screening guide](../data/screening/README.md) document this deviation. With no original record-level decisions from two independent reviewers, the original inter-rater agreement cannot be calculated.

A second-coder re-screening pass is welcome and would substantially strengthen the dataset's value for ML benchmarking.

---

## Why include the Burklund 2024 PTSD pilot despite its high RoB and COI?

Three reasons:

1. **Narrative completeness.** It is the most prominent recent clinical-translation claim and would be conspicuous by its absence.
2. **Honest critique.** Reading the manuscript with this study front-and-centre, with the COI and design issues clearly flagged, is more informative than reading without it.
3. **Anti-COI signal.** Excluding the study because of the COI would create the appearance of cherry-picking inclusions to support our conclusions. Including it with full RoB rating = High and the COI explicitly noted does the opposite.

The manuscript is explicit that this study should *not* be treated as evidence for affect-labelling efficacy in PTSD; this is consistent with how pre-registered SLRs handle commercial-bias concerns.

---

## Why exclude the foundational Schachter & Singer (1962) and James (1884) from the meta-analysis?

Both are theoretical / framework papers, not empirical affect-labelling manipulations. They are cited extensively in the manuscript's introduction as historical anchors but do not meet the eligibility criteria for the synthesis.

The eligibility criteria deliberately exclude pre-empirical theoretical antecedents, despite their canonical importance.

---

## What does the protocol document?

The author used the PROSPERO template but never submitted the protocol to the registry. The [working protocol](../prereg/PROSPERO_preregistration.md) contains updates made after completion. It records the intended design and deviations from it, without establishing prospective registration.

---

## Why is the "Independent labs" pooled estimate reported even though k = 3 is small?

The [results summary](../meta-analysis/results_summary.txt) reports the pooled estimate and both laboratory groups to make the comparison visible. The independent-lab group contains three studies, each contributing one contrast.

The interval for the independent-lab group includes zero. This observation alone cannot establish a difference between the groups.

---

## Why preserve the "Lieberman 2007 single-paper" status as foundational rather than treating it as one study among many?

Lieberman et al. (2007) is the foundational paper for the modern affect-labelling research program. Treating it as one study among many would understate its citation-driving role and the construct-validity claims that downstream studies make about *replicating Lieberman 2007*. The manuscript is explicit about this framing.

The [curated list](../data/screening/included_papers.csv) places Lieberman 2007 in the neuroimaging and neurostimulation subset. Its findings inform the narrative synthesis. It contributes no contrast or weight to the [peripheral physiology model](../meta-analysis/contrast_sources.csv).
