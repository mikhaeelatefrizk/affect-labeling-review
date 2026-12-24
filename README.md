# Putting feelings into words: a systematic review and meta-analysis of affect labeling

[Mikhaeel Atef Rizk Wahba](https://github.com/mikhaeelatefrizk) · Independent research · [Preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449) · [Manuscript](manuscript/manuscript.md) · [Changes](CHANGELOG.md)

Does putting a feeling into words change the body's response? This review looks at peripheral physiology, brain activity and self-reported experience. Only peripheral physiology is pooled here.

## What the numbers show

Eight contrasts from six studies give **Hedges’ g = −0.49** for peripheral responses. The 95% confidence interval for the mean is [−0.73, −0.26]. The **95% prediction interval [−1.07, +0.08] crosses zero**, so another study could plausibly find an effect in either direction.

**Before citing this estimate**, read the [source audit](docs/methodology-deep-dive.md#source-sensitivity).
Three inputs remain unresolved. In a post hoc check using one comparison per study,
omitting Tabibnia, Niles and Matejka together leaves three studies. Every 95%
interval checked in that subset includes zero. This shows substantial uncertainty.
The [288 fits](meta-analysis/README.md#check-source-sensitivity) reuse the same data.

![Forest plot showing eight contrasts and the pooled physiological estimate](figures/forest_plot.png)

| Check | Result | Interpretation |
| --- | --- | --- |
| [Primary model](meta-analysis/results_summary.txt) | I² = 36.2%, τ² = 0.0404 | Three contrasts share the Kircanski 2012 intervention arm. Treating them as independent may overstate precision. |
| [Omit one contrast](meta-analysis/leave_one_out.csv) | g from −0.59 to −0.45 | Each fit removes one row. |
| [Omit one study](meta-analysis/leave_one_study_out.csv) | g from −0.59 to −0.39 | Removing all three Kircanski contrasts together produces the least negative estimate. |

The [post hoc sensitivity table](meta-analysis/README.md#check-the-assumptions)
keeps all six studies. It varies the assumed correlation for the two paired studies
and shows each choice of a single Kircanski comparison alongside the original model.
The [Tabibnia omission check](meta-analysis/README.md#check-the-influence-of-the-unresolved-extraction)
shows how the estimate and intervals change when each of those 16 fits excludes
the unresolved extraction.

**How much does the interval method matter?** In a [post hoc analysis](meta-analysis/README.md#compare-estimators-and-confidence-intervals) with one comparison per study, the six-study estimates excluded zero across the interval methods checked. When the unresolved Tabibnia comparison was omitted, 28 of 36 modified Knapp–Hartung intervals included zero. None of the corresponding normal intervals did. These fits reuse the same studies. The counts cannot measure the probability of a true effect.

**Could the mean look stable while uncertainty changes?** The
[whole-study checks](meta-analysis/README.md#check-whole-study-influence)
remove each study in turn. In the worked example, omitting Matejka moves
the pooled estimate by just −0.0011, yet the modified 95% confidence interval
widens to include zero.

**Correction since the archived preprint.** The earlier regression reported the slope’s p-value for the intercept. The corrected exploratory intercept test gives p = .0052. Few studies, shared comparisons and dependence between standardized effects and standard errors limit interpretation. This diagnostic cannot establish publication bias. The pooled estimate is unchanged. See [methods and sources](docs/methodology-deep-dive.md).

## Trace a result to its source

**Working-copy corrections.** The [manuscript](manuscript/manuscript.md) now rounds
Table 1 directly from the computed values. Its table note and the
[effect-size CSV](meta-analysis/extracted_effect_sizes.csv) flag an unresolved
[Tabibnia extraction discrepancy](docs/methodology-deep-dive.md#tabibnia-extraction-check).
The numerical inputs and primary results are unchanged. These edits postdate
the [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449).

For each of the eight contrasts, [contrast_sources.csv](meta-analysis/contrast_sources.csv)
links the effect-size row to its publication, the reconstructed PubMed match and the
recorded risk-of-bias judgment. Use the [join instructions](meta-analysis/README.md#trace-a-contrast)
to see which comparisons come from the same study. A missing snapshot match does not
remove a study from the analysis.

The [study weights](meta-analysis/README.md#how-much-weight-does-each-study-carry)
show where the recorded assessments are incomplete. Fitzpatrick and Matejka
together carry **36.7% of the primary model weight** and **76.9% of the weight
in the non-UCLA group**. Both are marked “Not assessed” for risk of bias.
Their risk remains unknown.

## What survives of screening

For a new review, [compare two independently prepared screening logs offline](docs/extending-the-corpus.md#compare-two-reviewers-offline).
The comparison checks coverage and conflicting citations before counting agreements.
It flags differences in decisions, exclusion reasons and synthesis subsets for human
review. A complete comparison can still have disagreements.

**Try it without installing anything.** Save the [English and Arabic reader](scripts/screening-reader.html)
with GitHub’s **Download raw file** button. Open the saved HTML file in a browser.
Try the two fictional examples, then [inspect your comparison report](docs/extending-the-corpus.md#read-the-report-offline).
The reader runs locally. Keep reports private.

For a team discussion, [make a worksheet of flagged records](docs/screening-worksheet.md).
It checks the report against the three original files, keeps both votes and
leaves the final decision to the reviewers.

One reviewer screened the papers. The [written protocol](prereg/PROSPERO_preregistration.md) proposed two reviewers and was never submitted to PROSPERO. There is no inter-rater agreement estimate.

- The [original PRISMA flow](prisma/prisma_counts.csv) reports 100 inclusions. The original paper-level log is unavailable. The [curated list](data/screening/included_papers.csv) identifies 22 papers.
- The later PubMed search reported 3,901 hits. Its [saved snapshot](data/screening/derived_corpus.csv) contains 3,892 records. The reason for the nine-record difference is unknown.
- The [reconstructed log](data/screening/derived_screening_log.csv) contains 13 DOI matches, one title match and **3,878 unknowns**. Unmatched records cannot serve as verified exclusions. Read the [quality report](data/QUALITY_REPORT.md) before reuse.

The [match audit](data/screening/match_audit.csv) shows all 22 curated papers alongside
the saved PubMed metadata. Eight lack a snapshot match. Three linked papers warrant a
closer look because of a year difference, a title-only match or different title tokens.
The [field guide](data/screening/README.md#check-a-link) shows how to check each link.

## Check the interval table without installing packages

With Python 3.9 or newer, run this command from the repository root.

```sh
python -I -B meta-analysis/check_intervals.py
```

The [standalone check](meta-analysis/README.md#check-the-arithmetic-offline)
recalculates 96 fits from the recorded effect sizes, sample sizes and designs.
It needs two CSV files and no network connection. It leaves both files unchanged.
Add `--influence` to check the 216 whole-study comparisons in
[`study_influence_v1.csv`](meta-analysis/study_influence_v1.csv) as well.
A match verifies arithmetic under the stated assumptions. The study extractions
and risk-of-bias judgments still require review.

## Reproduce the analysis

Use Python 3.11 in a fresh virtual environment. Only installation needs a network connection.

```sh
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests
python scripts/reproduce.py verify
```

The verifier rebuilds in a temporary directory, compares seventeen text outputs byte for byte and checks the format of eight figure files. It leaves your working files intact. To update saved outputs intentionally, run `python scripts/reproduce.py build`. Figures can render differently across systems.

[Reproduction guide](docs/reproducibility-guide.md) · [Analysis code](meta-analysis/) · [Search strategy](data/searches/search_strategy.md) · [Risk of bias](supplementary/) · [PRISMA checklist](prisma/PRISMA_2020_checklist.md) · [Guides for readers](docs/)

## Citation and version history

The [archived preprint v1.1.1](https://doi.org/10.5281/zenodo.22306449) predates the
corrections on this branch. [CITATION.cff](CITATION.cff) gives the preferred citation
for that exact version. If you use the revised analysis, also record the Git commit
you used. The Zenodo concept DOI `10.5281/zenodo.20109595` identifies the work across
archived versions.

## License

Three licenses by content category:

- **Code** (`*.py`, `Makefile`, CI configs, schemas): MIT — see [`LICENSE-CODE`](LICENSE-CODE).
- **Manuscript and figures**: CC-BY-4.0 — see [`LICENSE-MANUSCRIPT`](LICENSE-MANUSCRIPT).
- **Data files**: CC-BY-4.0 — see [`LICENSE-DATA`](LICENSE-DATA).

See [`LICENSE`](LICENSE) for the at-a-glance map.

## Contributing

Errata, reproducibility issues, and data corrections are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow and the issue templates under [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/).

## Contact

Open an issue on this repository, or use the email in [`CITATION.cff`](CITATION.cff) for matters that aren't suitable for a public issue. ORCID: [0009-0006-1069-9558](https://orcid.org/0009-0006-1069-9558).
