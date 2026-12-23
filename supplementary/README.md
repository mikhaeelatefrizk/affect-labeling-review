# `supplementary/`

Risk-of-bias assessments, the figure that visualises them, and the per-study reasoning behind each judgment.

## Contents

| File | What it is |
|---|---|
| [`risk_of_bias.csv`](risk_of_bias.csv) | 21 rows × 9 columns. Per-study risk-of-bias ratings across 5 domains plus an overall judgment, plus a key-concerns narrative column. Covers RCTs, NRSI, within-subjects fMRI, and four meta-analyses synthesised narratively. Two rows (Fitzpatrick 2019, Matejka 2013) were added in v1.1.1 with every domain `Not assessed`; a formal assessment is pending. |
| [`build_rob_figure.py`](build_rob_figure.py) | Generator script for the traffic-light summary figure. |
| [`risk_of_bias_explanation.md`](risk_of_bias_explanation.md) | Per-study, per-domain rationale for every RoB judgment in the CSV. The reasoning behind the codes. **The CSV is the data; this markdown is the why.** |

## Tools used

| Design type | Tool |
|---|---|
| Randomised controlled trials | RoB 2 (Sterne et al., 2019, *BMJ*, 366, l4898) |
| Non-randomised intervention studies | ROBINS-I (Sterne et al., 2016, *BMJ*, 355, i4919) |
| Within-subjects experimental fMRI / behavioural | Adapted NRSI tool (no validated tool exists; we focused on order/fatigue confounding, measurement, and reporting) |
| Coordinate-based / image-based meta-analyses | Only the measurement and reporting domains assessed (others marked N/A) |
| Certainty of the evidence by outcome | GRADE was proposed. No outcome-level ratings are documented. |

See the [methods and limits](../docs/methodology-deep-dive.md#was-certainty-rated-for-each-outcome) and the [reporting checklist](../prisma/PRISMA_2020_checklist.md), items 15 and 22.

## Coding scheme

| Code | Meaning |
|---|---|
| `L` | Low risk |
| `S` | Some concerns |
| `M` | Moderate |
| `H` | High risk |
| `−` (em-dash) | Not applicable |
| `N` | Not assessed (row present, formal assessment pending) |

These are the display codes used in the figure script and the explanation headings. The CSV itself stores the full strings `Low`, `Some concerns`, `Moderate`, `High`, `N/A`, `Not assessed`.

Symbols in the figure: `+` (Low) / `−` (Some/Moderate) / `x` (High) / `?` (N/A, grey; Not assessed, darker grey).

## How to re-run

```bash
python supplementary/build_rob_figure.py
```

Regenerates `figures/rob_summary.png` and `figures/rob_summary.pdf`. The plot shows 17 primary studies, including two with no assessment. It excludes four narrative meta-analyses. Rendering may vary across systems.

## How to contest a judgment

Open a [data correction issue](https://github.com/mikhaeelatefrizk/affect-labeling-review/issues/new?template=data_correction.yml) with the proposed alternative judgment and supporting evidence. For an accepted correction, update the rationale and the corresponding row in the source CSV, then rebuild and verify the outputs.

## License

Code (`build_rob_figure.py`): MIT. Data (`risk_of_bias.csv`): CC-BY-4.0. Documentation (`risk_of_bias_explanation.md`, this README): CC-BY-4.0.
