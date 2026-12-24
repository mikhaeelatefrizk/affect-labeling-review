# PRISMA 2020 Checklist

**Corrected working checklist.** This crosswalk follows the working manuscript. The [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449) predates the corrections to Table 1 and the Tabibnia extraction note, the intercept correction and the added sensitivity checks.

> Page, M. J., McKenzie, J. E., Bossuyt, P. M., et al. (2021). The PRISMA 2020 statement: An updated guideline for reporting systematic reviews. *BMJ*, 372, n71. https://doi.org/10.1136/bmj.n71

This checklist documents how each PRISMA 2020 item is reported in the open-research package. "Reported on" columns reference the manuscript and supplementary files in the [`mikhaeelatefrizk/affect-labeling-review`](https://github.com/mikhaeelatefrizk/affect-labeling-review) repository. All file paths are relative to the repository root.

---

## TITLE

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 1 | Identify the report as a systematic review. | `manuscript/manuscript.md` title | "A systematic review and meta-analysis of affect labeling" appears in the title. |

## ABSTRACT

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 2 | Provide a structured abstract that includes (as applicable) background, objectives, data sources, study eligibility criteria, participants and interventions, study appraisal and synthesis methods, results, limitations, conclusions and implications, and registration. | `manuscript/manuscript.md` §"Abstract" | Structured: Background / Methods / Results / Conclusions / Written protocol / Open data and code. |

## INTRODUCTION

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 3 | Describe the rationale for the review in the context of existing knowledge. | `manuscript/manuscript.md` §1 | Six paragraphs trace the construct from Stoic philosophy through Schachter & Singer (1962), Hariri (2000, 2003), Lieberman et al. (2007), and the modern replication crisis literature. |
| 4 | Provide an explicit statement of the objective(s) or question(s) the review addresses. | `manuscript/manuscript.md` §1 final paragraph; `prereg/PROSPERO_preregistration.md` §6 | Four interlocking questions: cumulative evidence, robustness, moderators, clinical calibration. |

## METHODS

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 5 | Specify the inclusion and exclusion criteria for the review and how studies were grouped for the syntheses. | `manuscript/manuscript.md` §2.2; `prereg/PROSPERO_preregistration.md` §10–13; `data/exclusion_reason_codebook.md` | Inclusion in §2.2; per-stage exclusion-reason codebook with definitions. |
| 6 | Specify all databases, registers, websites, organisations, reference lists, and other sources searched or consulted to identify studies. Specify the date when each source was last searched or consulted. | `manuscript/manuscript.md` §2.3; `prereg/PROSPERO_preregistration.md` §7; `data/searches/search_strategy.md` | PubMed, PsycINFO, Web of Science Core, Scopus, Cochrane Central, ClinicalTrials.gov, OSF Registries, PsyArXiv, bioRxiv. Search window Q1–Q2 2026. |
| 7 | Present the full search strategies for all databases, registers, and websites, including any filters and limits used. | `data/searches/search_strategy.md`; `prereg/PROSPERO_preregistration.md` §7 | Boolean string reproduced verbatim; no language or date restrictions at database level. PRISMA-S checklist in `data/searches/PRISMA-S_checklist.md`. |
| 8 | Specify the methods used to decide whether a study met the inclusion criteria of the review, including how many reviewers screened each record and each report retrieved, whether they worked independently, and if applicable, details of automation tools used in the process. | `manuscript/manuscript.md` §2.4; `prereg/PROSPERO_preregistration.md` §19 (with deviation note) | Single-coder execution (deviation from two-reviewer protocol). No automation tools used at screening. |
| 9 | Specify the methods used to collect data from reports, including how many reviewers collected data from each report, whether they worked independently, any processes for obtaining or confirming data from study investigators, and if applicable, details of automation tools used in the process. | `manuscript/manuscript.md` §2.5; `prereg/PROSPERO_preregistration.md` §20 | Single-coder data extraction (deviation noted). Authors contacted for missing statistics where contact was discoverable. |
| 10a | List and define all outcomes for which data were sought. Specify whether all results that were compatible with each outcome domain in each study were sought, and if not, the methods used to decide which results to collect. | `manuscript/manuscript.md` §2.5; `prereg/PROSPERO_preregistration.md` §15–17 | Primary: peripheral physiology (SCR, HR, HRV, LPP, FPS). Secondary (narrative): amygdala BOLD, vlPFC/mPFC BOLD, self-report, clinical change. |
| 10b | List and define all other variables for which data were sought (e.g., participant and intervention characteristics, funding sources). Describe any assumptions made about any missing or unclear information. | `manuscript/manuscript.md` §2.5; `meta-analysis/extracted_effect_sizes.csv` columns | Sample size (n1, n2), lab affiliation (UCLA / independent), design (between/within), study identifier, year. |
| 11 | Specify the methods used to assess risk of bias in the included studies, including details of the tool(s) used, how many reviewers assessed each study and whether they worked independently, and if applicable, details of automation tools used in the process. | `manuscript/manuscript.md` §2.6; `supplementary/risk_of_bias.csv`; `supplementary/risk_of_bias_explanation.md` | One reviewer used RoB 2 for randomized trials, ROBINS-I for non-randomized interventions and an adapted NRSI tool for within-subject designs. The table covers a subset of studies. |
| 12 | Specify for each outcome the effect measure(s) (e.g., risk ratio, mean difference) used in the synthesis or presentation of results. | `manuscript/manuscript.md` §2.5, §2.7; `prereg/PROSPERO_preregistration.md` §15 | Hedges' *g* (small-sample-corrected standardized mean difference) for the primary meta-analysis. |
| 13a | Describe the processes used to decide which studies were eligible for each synthesis (e.g., tabulating the study intervention characteristics and comparing against the planned groups for each synthesis). | `manuscript/manuscript.md` §2.7 and §3.3, `data/screening/included_papers.csv` | The curated list identifies the synthesis subset. Eight contrasts from six studies enter the physiology analysis. |
| 13b | Describe any methods required to prepare the data for presentation or synthesis, such as handling of missing summary statistics or data conversions. | `manuscript/manuscript.md` §§3.3–3.4 and Table 1, `meta-analysis/run_meta_analysis.py`, `docs/methodology-deep-dive.md` | The review corrects *d* for small-sample bias to obtain Hedges’ *g*. The table note describes the Kircanski sign convention and approximate intervals and the unresolved Tabibnia degrees of freedom. |
| 13c | Describe any methods used to tabulate or visually display results of individual studies and syntheses. | `figures/forest_plot.png/.pdf`; `figures/funnel_plot.png/.pdf`; `figures/rob_summary.png/.pdf`; `figures/prisma_flow.png/.pdf`; `manuscript/manuscript.md` §3 | Forest plot with study-level CIs and pooled diamond; funnel plot with pseudo-CI envelope; RoB traffic-light summary; PRISMA 2020 flow diagram. All deterministically regenerable from `make figures`. |
| 13d | Describe any methods used to synthesize results and provide a rationale for the choice(s). If meta-analysis was performed, describe the model(s), method(s) to identify the presence and extent of statistical heterogeneity, and software package(s) used. | `manuscript/manuscript.md` §2.7; `meta-analysis/run_meta_analysis.py` | Random-effects (DerSimonian-Laird τ²); Cochran's Q, I², τ², 95% prediction interval; Python `numpy`, `pandas`, `scipy`. Code is open and reproducible. |
| 13e | Describe any methods used to explore possible causes of heterogeneity among study results (e.g., subgroup analysis, meta-regression). | `manuscript/manuscript.md` §2.7; `prereg/PROSPERO_preregistration.md` §22 | The written plan proposed moderators above I² = 50%. The primary I² was 36.2%. The working analysis reports descriptive estimates by laboratory group. |
| 13f | Describe any sensitivity analyses conducted to assess robustness of the synthesized results. | `manuscript/manuscript.md` §2.7 and §3.3, `meta-analysis/README.md` | Contrast omission and descriptive laboratory groups. Post hoc checks omit whole studies, vary paired correlations and the shared-arm comparator, compare three variance estimators and examine small-sample confidence intervals. |
| 14 | Describe any methods used to assess risk of bias due to missing results in a synthesis (arising from reporting biases). | `manuscript/manuscript.md` §§2.7 and 3.3 | Exploratory funnel plot and intercept regression. Standardized outcomes and shared contrasts limit interpretation. |
| 15 | Describe any methods used to assess certainty (or confidence) in the body of evidence for an outcome. | `manuscript/manuscript.md` §2.6 | The protocol proposed GRADE. The available record does not document how the reviewer applied each domain to individual outcomes. |

## RESULTS

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 16a | Describe the results of the search and selection process, from the number of records identified in the search to the number of studies included in the review, ideally using a flow diagram. | `figures/prisma_flow.png/.pdf`; `prisma/prisma_counts.txt`; `prisma/prisma_counts.csv`; `manuscript/manuscript.md` §3.1 | The historical counts are 1,889 → 1,571 → 282 → 100. The final count mixes papers and contrasts (see `data/QUALITY_REPORT.md`). |
| 16b | Cite studies that might appear to meet the inclusion criteria, but which were excluded, and explain why they were excluded. | `manuscript/manuscript.md` §§2.4 and 3.3, `data/exclusion_reason_codebook.md` | The flow records aggregate reasons for exclusion. The original paper-level decisions are unavailable. Section 3.3 explains the removal of the McRae contrast from the quantitative synthesis. |
| 17 | Cite each included study and present its characteristics. | `references.bib`; `data/screening/included_papers.csv`; `meta-analysis/extracted_effect_sizes.csv`; `supplementary/risk_of_bias.csv` | The curated list identifies 22 papers. The number of distinct papers among the 100 historical inclusions remains unknown. |
| 18 | Present assessments of risk of bias for each included study. | `supplementary/risk_of_bias.csv`; `figures/rob_summary.png/.pdf`; `supplementary/risk_of_bias_explanation.md` | The figure covers 17 primary studies, including two awaiting assessment (Fitzpatrick 2019 and Matejka 2013). The table also lists four meta-analyses. |
| 19 | For all outcomes, present, for each study: (a) summary statistics for each group (where appropriate) and (b) an effect estimate and its precision (e.g., confidence/credible interval), ideally using structured tables or plots. | `manuscript/manuscript.md` Table 1 and §3.4, `meta-analysis/extracted_effect_sizes.csv`, `figures/forest_plot.png/.pdf` | Eight contrasts with Hedges’ *g* and 95% intervals. Group-level statistics are incomplete. Section 3.4 distinguishes raw Kircanski scores from the adjusted change contrasts. |
| 20a | For each synthesis, briefly summarise the characteristics and risk of bias among contributing studies. | `manuscript/manuscript.md` §3.3, `meta-analysis/contrast_sources.csv` | The contrast table links each study to available judgments and identifies missing assessments. |
| 20b | Present results of all statistical syntheses conducted. If meta-analysis was done, present for each the summary estimate and its precision (e.g., confidence/credible interval) and measures of statistical heterogeneity. If comparing groups, describe the direction of the effect. | `manuscript/manuscript.md` §3.3; `meta-analysis/results_summary.txt` | Pooled *g* = −0.49 [−0.73, −0.26], *p* < .001, *I*² = 36.2%, τ² = 0.040, 95% PI [−1.07, +0.08]. |
| 20c | Present results of all investigations of possible causes of heterogeneity among study results. | `manuscript/manuscript.md` §3.3, §4.3; `meta-analysis/results_summary.txt` | The descriptive estimates are *g* = −0.74 [−1.02, −0.47], *I*² = 0% for the UCLA group and *g* = −0.23 [−0.51, +0.05], *I*² = 23.6% for the other studies. The analysis cannot isolate a laboratory effect. |
| 20d | Present results of all sensitivity analyses conducted to assess the robustness of the synthesized results. | `meta-analysis/leave_one_out.csv`, `meta-analysis/leave_one_study_out.csv`, `meta-analysis/assumption_sensitivity.csv`, `meta-analysis/tabibnia_omission_v1.csv`, `meta-analysis/estimator_intervals_v1.csv`, `meta-analysis/study_influence_v1.csv` | Omissions from the primary fit give estimates from −0.59 to −0.45 by contrast and −0.59 to −0.39 by study. The estimator table compares 96 fits, including 72 with one comparison per study and Hartung–Knapp intervals. The influence table pairs the 36 six-study fits among those 72 with all six individual study omissions. |
| 21 | Present assessments of risk of bias due to missing results (arising from reporting biases) for each synthesis assessed. | `manuscript/manuscript.md` §3.3 and `figures/funnel_plot.png` | Intercept −4.325, SE 1.011, *p* = .0052. This exploratory result cannot establish publication bias. |
| 22 | Present assessments of certainty (or confidence) in the body of evidence for each outcome assessed. | `manuscript/manuscript.md` §§2.6 and 4.6 | The discussion describes limitations. Outcome-level GRADE ratings are unavailable. |

## DISCUSSION

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 23a | Provide a general interpretation of the results in the context of other evidence. | `manuscript/manuscript.md` §4.1, §4.4 | "What is true" / "Boundary conditions: a calibrated map" sections. |
| 23b | Discuss any limitations of the evidence included in the review. | `manuscript/manuscript.md` §4.6 | Six limitations include small samples, laboratory concentration, outcome choice, shared comparisons, language coverage and single-reviewer screening. |
| 23c | Discuss any limitations of the review processes used. | `manuscript/manuscript.md` §4.6 (item 6); `prereg/PROSPERO_preregistration.md` §19 (deviation note) | Single-coder screening; no inter-rater agreement available. |
| 23d | Discuss implications of the results for practice, policy, and future research. | `manuscript/manuscript.md` §4.5, §4.7, §5 | Section 4.5 = clinical translation; §4.7 = methodological recommendations; §5 = future directions. |

## OTHER INFORMATION

| # | Item | Reported on | Notes |
|---|------|-------------|-------|
| 24a | Provide registration information for the review, including the register name and registration number, or state that the review was not registered. | `manuscript/manuscript.md` §2.1; `prereg/PROSPERO_preregistration.md` §26 | Protocol authored PROSPERO-compatible (CRD template) but not formally submitted to the PROSPERO registry. The full protocol is open in `prereg/`. |
| 24b | Indicate where the review protocol can be accessed, or state that a protocol was not prepared. | `prereg/PROSPERO_preregistration.md`; permanent archive at Zenodo DOI [10.5281/zenodo.20109595](https://doi.org/10.5281/zenodo.20109595) | Open and version-controlled. |
| 24c | Describe and explain any amendments to information provided at registration or in the protocol. | `prereg/PROSPERO_preregistration.md` §§19–22, `manuscript/manuscript.md` §§2.1, 2.4, 2.7 and 4.6 | One reviewer screened and extracted the data. The primary model treats shared comparisons as independent and omits the planned three-level structure and laboratory clustering. |
| 25 | Describe sources of financial or non-financial support for the review, and the role of the funders or sponsors in the review. | `prereg/PROSPERO_preregistration.md` §5; `manuscript/manuscript.md` "Funding" footnote | Unfunded. No financial sponsor; the named contact's time was uncompensated. |
| 26 | Declare any competing interests of review authors. | `prereg/PROSPERO_preregistration.md` §5; `manuscript/manuscript.md` "Conflicts of interest" footnote | No declared competing interests. The Burklund et al. (2024) **included** study has a documented commercial COI (NeuroGen Technologies); the review author has none. |
| 27 | Report which of the following are publicly available and where they can be found: template data collection forms; data extracted from included studies; data used for all analyses; analytic code; any other materials used in the review. | `README.md`, `data/README.md`, `manuscript/manuscript.md` under Data and code availability | Public materials include the aggregate flow counts, reconstructed log, saved effect sizes and code. The original paper-level decisions and database exports are unavailable. |

---

## Scope of the checklist

The 42 entries point to the available records. A reference to a file does not establish complete reporting or independent validation. In particular, the original screening decisions, the remaining inclusion records and some risk-of-bias assessments are unavailable. Revisit items 16–20 and 24 when those records or the analysis change.
