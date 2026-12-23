# Risk-of-bias judgments — per-study rationale

> Companion document to [`risk_of_bias.csv`](risk_of_bias.csv). For each study assessed, this document explains the rationale behind the per-domain ratings and the overall judgment, so that any reader (especially a re-screener) can verify, contest, or extend the assessment.

The instruments used:

- **RoB 2** (Sterne et al., 2019, *BMJ*, 366, l4898) for randomised trials, with five domains: D1 randomisation; D2 deviations from intended interventions; D3 missing outcome data; D4 outcome measurement; D5 selective reporting.
- **ROBINS-I** (Sterne et al., 2016, *BMJ*, 355, i4919) for non-randomised intervention studies, with seven domains; collapsed to five for compactness.
- **Adapted NRSI tool** for within-subjects experimental designs (no validated tool exists for AL within-subjects fMRI), focusing on order/fatigue confounding, measurement, and reporting.

Ratings, as the strings actually used in `risk_of_bias.csv`: **Low** · **Some concerns** · **Moderate** · **High** · **N/A** (not applicable) · **Not assessed** (row added without a formal assessment; see the v1.1.1 note below). The single-letter codes used in the section headings and in `build_rob_figure.py` (L / S / M / H / − / N) are display abbreviations of those strings, not the values stored in the CSV.

---

## Randomised controlled trials (RCTs)

### Kircanski, Lieberman, & Craske (2012) · *Psychological Science*

The [original report](https://pmc.ncbi.nlm.nih.gov/articles/PMC4721564/) describes the procedure on pp. 1087–1088, the skin conductance response (SCR) comparison on p. 1089 and masking limits on p. 1090. The codes below reproduce the saved assessment. The additional source check does not constitute a fresh risk-of-bias assessment.

- **D1 Randomisation · L.** The authors report random assignment across four groups. The recorded allocation counts do not establish concealment.
- **D2 Deviations · L.** Participants completed exposure trials on Days 1 and 2 and returned on Day 9. The earlier rationale incorrectly described a single session. The judgment needs reassessment against this schedule.
- **D3 Missing data · L.** The report describes 88 completers. The exact number in each SCR comparison is unconfirmed. The review cannot establish complete-case analysis from allocation counts alone.
- **D4 Measurement · S.** The experimenters fitting equipment and coding behavioral approach knew the assignments. The influence, if any, of that knowledge on SCR measurement is unclear.
- **D5 Reporting · L.** The saved review supplies no registration identifier or prespecified analysis plan supporting the earlier claim about registered outcomes. Reassess this judgment if such a record becomes available.
- **Overall · S.** The original assessment records concerns about measurement. Questions about the other domains remain open.

### Tabibnia, Lieberman, & Craske (2008), Experiment 2 · *Emotion*

The [Experiment 2 report](https://pmc.ncbi.nlm.nih.gov/articles/PMC4727455/) and the [extraction check](../docs/methodology-deep-dive.md#tabibnia-extraction-check) distinguish allocation from the sample used in the Day 8 test.

- **D1 Randomisation · L.** The authors report assignment to three conditions. The review compares unrelated negative words with exposure alone.
- **D2 Deviations · S.** The instructions could reveal the assigned condition to participants. The record does not quantify resulting deviations.
- **D3 Missing data · L.** The exact pairwise analysis counts are unresolved. Retain the code for traceability pending reassessment.
- **D4 Measurement · L.** The outcome was a physiological recording.
- **D5 Reporting · L.** The saved review does not identify a registration against which all outcomes were checked. The earlier claim of complete reporting against a registry is withdrawn.
- **Overall · S.** The saved assessment records some concerns.

### Niles, Craske, Lieberman, & Hur (2015) · *Behaviour Research and Therapy*

- **D1 Randomisation: L.** Random assignment confirmed.
- **D2 Deviations: S.** Pre-registration was not located by the review team. The protocol-execution match is plausible but not externally verifiable. Marked S.
- **D3 Missing data: L.** Reasonable retention.
- **D4 Measurement: L.** Non-specific SCR (NS-SCR) is objective.
- **D5 Reporting: S.** Outcome reporting is scattered across measures (NS-SCR during recovery is a specific, narrow window). Marked S because the most-cited result is the recovery-window contrast, which raises the question of selective emphasis.
- **Overall: S.**

### Plaisted, Waite, & Creswell (2022) · *Behaviour Research and Therapy*

- **D1–D5 · L.** These are the original ratings. The review could not confirm a registration or prespecified analysis plan from the records checked. Reassess D5 if that evidence becomes available.
- **Overall · L.** The [published report](https://pubmed.ncbi.nlm.nih.gov/34847497/) includes heart rate, self-rated anxiety and observer-rated anxiety. Reporting a null result alone cannot establish statistical power or rule out selective reporting. The saved assessment provides no basis to rank this trial above all others.

---

## Non-randomised intervention study (ROBINS-I)

### Burklund, Davies, Niles, Torre, Brown, Vinograd, Lieberman, & Craske (2024) — PTSD pilot · *Frontiers in Psychology*

- **D1 Randomisation: H.** Open-label single-arm pilot trial; no random allocation, no control arm.
- **D2 Deviations: H.** Open-label design means the manipulation is fully unblinded; expectancy effects cannot be separated from the affect-labelling-specific mechanism.
- **D3 Missing data: S.** ~13 completers reported; selective inclusion of completers in main analyses noted.
- **D4 Measurement: S.** Self-report and clinician-rated outcomes are not blinded to condition.
- **D5 Reporting: H.** Selective focus on within-subject pre-post effect sizes; selective emphasis given that the study is also flagged for **commercial conflict of interest** — the lead author is an independent contractor at NeuroGen Technologies Inc., a private company developing affect-labelling-based PTSD interventions.
- **Overall: H.** This study is included for narrative completeness in the clinical-applications section but should not be treated as evidence for affect labelling's clinical efficacy in PTSD.

### Fitzpatrick, Ip, Krantz, Zeifman, & Kuo (2019) · *Behaviour Research and Therapy*

- **D1–D5: Not assessed.** Overall: **Not assessed.**
- Non-randomised within-subject experiment (healthy-control skin-conductance contrast, *n* = 30). The study contributes one effect size to the meta-analysis and enters the independent-lab stratum, but through v1.1.0 it had no row in `risk_of_bias.csv`. The row was added in v1.1.1 to close that coverage gap; a formal ROBINS-I assessment is pending and no domain judgment has been invented in the meantime.

### Matejka, Kazzer, Seehausen, Bajbouj, Klann-Delius, Menninghaus, Jacobs, Heekeren, & Prehn (2013) · *Frontiers in Psychology*

- **D1–D5: Not assessed.** Overall: **Not assessed.**
- Non-randomised within-subject experiment (emotion- vs. fact-verbalisation skin-conductance contrast, *n* = 23). As with Fitzpatrick (2019), the study is meta-analysed and enters the independent-lab stratum but had no risk-of-bias row through v1.1.0. Added in v1.1.1; formal ROBINS-I assessment pending.

---

## Within-subjects fMRI / neurophysiology (adapted NRSI tool)

### Lieberman, Eisenberger, Crockett, Tom, Pfeifer, & Way (2007) · *Psychological Science*

- **D1 Selection / order: M.** Within-subjects fMRI block design with N = 30. The sample size is small for fMRI inference (Button et al. 2013); confounding from order effects is partially counterbalanced. Marked M to reflect small-sample inferential limits.
- **D2 Deviations: L.** Within-subjects task is straightforward.
- **D3 Missing data: L.** Excluded scans are documented.
- **D4 Measurement: L.** BOLD signal in pre-defined ROIs is objective.
- **D5 Reporting: M.** Cluster thresholds pre-date Eklund et al. (2016) cluster-failure correction; ROI definition was not pre-registered. Marked M to acknowledge the era's analytic standards.
- **Overall: M.** Foundational paper; the result is plausibly replicable but with smaller effect sizes and tighter inference under modern standards.

### Hariri, Bookheimer, & Mazziotta (2000) · *NeuroReport*

- **D1: M.** N = 11, very small even for the era.
- **D2: L.** D3: L. D4: L.
- **D5: M.** Reported correlations may be inflated (Vul et al. 2009 *voodoo correlations* concern).
- **Overall: M.** Foundational; treat effect-size estimates with skepticism due to small-sample inferential limits.

### Hariri, Mattay, Tessitore, Fera, & Weinberger (2003) · *Biological Psychiatry*

- **D1–D5: All L.**
- **Overall: L.** N = 11 is small, but concurrent SCR cross-validates the fMRI signal and provides a second data stream that is less susceptible to fMRI-specific inference issues.

### Torrisi, Lieberman, Bookheimer, & Altshuler (2013) — DCM · *NeuroImage*

- **D1: M.** Dynamic causal modelling involves substantial researcher degrees of freedom in model selection.
- **D2: L.** D3: L. D4: L.
- **D5: M.** Partial reanalysis of prior data; selective model reporting is plausible.
- **Overall: M.**

### Burklund, Creswell, Irwin, & Lieberman (2014) · *Frontiers in Psychology*

- **D1: M.** Modest N; same lab as the foundational Lieberman 2007 paper.
- **D2: L.** D3: L. D4: L.
- **D5: M.** ROI strategy partially data-driven.
- **Overall: M.**

### Vives, Costumero, Ávila, & Costa (2021) · *Affective Science*

- **D1–D5: All L.**
- **Overall: L.** Independent lab; clear language manipulation (foreign-language vs. native); pre-specified ROI strategy. Reports the opposite-direction effect (foreign-language labelling increases amygdala activation) — a substantive, well-documented contradiction of the canonical claim.

---

## Behavioural / self-report (within-subjects, validated tasks)

### Nook, Satpute, & Ochsner (2021) · *Affective Science*

- **D1–D5: All L.**
- **Overall: L.** Independent lab; clean design; replicated in two studies; data and code on OSF. Reports that emotion naming **impedes** subsequent reappraisal and acceptance — a substantive, well-replicated contradiction of the construct's clinical optimism.

### Ariely, Mokady, Reggev, & Anholt (2026) · *Affective Science*

- **D1–D5: All L.**
- **Overall: L.** Pre-registered conceptual replication of Nook et al. (2021); independent lab; combined N = 226 across two studies.

### Vlasenko, Rogers, & Waugh (2021) · *Cognition and Emotion*

- **D1–D5: All L.**
- **Overall: L.** Independent lab; four studies with consistent direction (labelling **intensifies** positive emotion); total N = 405.

### Levy-Gigi & Shamay-Tsoory (2022) · *PLOS ONE*

- **D1–D5: All L.**
- **Overall: L.** Independent lab; intensity moderator clearly tested.

---

## Coordinate-based / image-based meta-analyses (synthesised narratively)

### Costafreda, Brammer, David, & Fu (2008) — k = 385 · *Brain Research Reviews*

- **D4 Measurement: L.** D5 Reporting: L.
- **Overall: L.** Large k; predictor coding documented. Caveat: between-study heterogeneity inherent to ALE meta-analyses bounds the certainty of the synthesis.

### Brooks, Shablack, Gendron, Satpute, Parrish, & Lindquist (2017) — k = 386 · *SCAN*

- **D4: L.** D5: L. **Overall: L.** Large k; clear inclusion criteria; outputs are activation density rather than effect size — affects how to integrate with the present meta-analysis (used as a narrative anchor only).

### Buhle, Silvers, Wager, Lopez, Onyemekwu, Kober, Weber, & Ochsner (2014) · *Cerebral Cortex*

- **D4: L.** D5: L. **Overall: L.** Reappraisal-focused; affect labelling is not directly synthesised but is informative for context on the broader emotion-regulation neural circuit.

### Berboth & Morawetz (2021) · *Neuropsychologia*

- **D4: L.** D5: L. **Overall: L.** PPI connectivity meta-analysis; left-vlPFC convergence is directly relevant for the lateralisation claim made by Lieberman et al. (2007). The contradiction is noted in the manuscript as a structural challenge to the canonical RVLPFC story.

---

## Cross-study summary of bias signals

| Bias signal | Affected studies | Implication |
|-------------|------------------|-------------|
| Single-laboratory concentration | Lieberman 2007, Hariri 2000, Hariri 2003, Burklund 2014, Burklund 2024, Niles 2015, Tabibnia 2008, Kircanski 2012, Torrisi 2013 (UCLA / collaborators) | The [descriptive laboratory-group estimates](../meta-analysis/README.md#how-much-weight-does-each-study-carry) use three studies in each group. Different designs and outcomes prevent attribution of the gap to laboratory affiliation alone. |
| Small-sample fMRI | Lieberman 2007, Hariri 2000, Hariri 2003, Torrisi 2013, Burklund 2014 | Effect-size estimates may be inflated; whole-brain power to detect the canonical circuit at modern standards is limited. |
| Commercial COI | Burklund 2024 | Excluded from quantitative synthesis; included only narratively in clinical applications with COI flag. |
| Pre-registration absent | Lieberman 2007, Hariri 2000/2003, Niles 2015 | Selective-reporting risk; all moderate-confidence findings should be re-examined when high-quality replications appear. |

## How to use this document

- For **journal peer reviewers**: this is the source of truth for per-study RoB rationales. The CSV is machine-readable; this markdown is the reasoning.
- For **second-coder re-screeners**: please contest any judgment by opening a [data correction issue](https://github.com/mikhaeelatefrizk/affect-labeling-review/issues/new?template=data_correction.yml). Provide the alternative judgment with supporting evidence; the rationale here will be updated and the CSV regenerated.
- For **ML researchers**: the per-domain values in the CSV (`Low`, `Some concerns`, `Moderate`, `High`, `N/A`, `Not assessed`) are stable categorical labels suitable for downstream modelling (e.g., predicting RoB from full-text features). Treat `Not assessed` as missing, not as a judgment.

---

*This document is part of the open-research package archived at Zenodo DOI [10.5281/zenodo.20109595](https://doi.org/10.5281/zenodo.20109595). Last updated for v1.1.1 (September 2026).*
