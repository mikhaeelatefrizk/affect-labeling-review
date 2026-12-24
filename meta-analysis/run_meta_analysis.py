"""
Random-effects meta-analysis of affect labeling effects on peripheral
psychophysiology (skin conductance and heart rate).

Run `python meta-analysis/run_meta_analysis.py` to regenerate the effect-size
and sensitivity tables, pooled summary, forest and funnel plots.
The eight contrasts are from six studies. The published model treats each
contrast as independent, including three comparisons with a shared arm.
"""

from itertools import product
from math import fsum
from numbers import Integral, Real
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq

# The archived numerical inputs are fixed for reproducibility. "unresolved"
# means the source check did not establish the saved transformation or its
# sample, not that the paper is invalid. See docs/methodology-deep-dive.md.
# J = 1 - 3/(4*df - 1) converts d to g. A negative sign favors lower arousal.
#
# CORRECTION HISTORY. Through v1.0.1 this list carried nine rows, three of them
# (Plaisted 2022, McRae 2010, Fitzpatrick 2019) round stand-in values encoding
# "the report describes a null" rather than extracted standardized mean
# differences, while the header claimed all values were extracted. Those three
# carried ~70% of the fixed-effect weight of the independent-lab stratum, which
# is what produces the lab-stratified contrast. They have been resolved:
#
#   Plaisted 2022    0.00  -> -0.220  extracted from Table 2 (n corrected
#                                     20/20 -> 27/27; three-arm RCT, N=81)
#   Fitzpatrick 2019 -0.10 -> -0.036  extracted from Table 3 (n corrected
#                                     15/15 -> 30 within-subject)
#   McRae 2010       +0.10 -> DROPPED
#
# McRae 2010 is excluded rather than estimated. The paper is closed access with
# no repository copy, so no statistic could be recovered, and the contrast as
# previously coded ("subjective AL vs. passive") appears not to exist in it:
# the design compares subjective against OBJECTIVE labelling across four
# exposure durations, and the reported finding is an interaction rather than a
# labelling-versus-control mean difference. Coding an unreadable paper against
# a contrast it may not contain is not defensible, so it is documented here as
# an exclusion. It can be reinstated if the full text is obtained.

KIRCANSKI_NOTE = (
    "SCR change from immediate to one-week posttest, planned comparison in the adjusted "
    "analysis (Kircanski et al., 2012, p. 1089). The reported d is signed negative here "
    "for lower arousal. The review approximates its variance using 22 assigned per group. "
    "The exact SCR analysis counts and standardizer are unconfirmed."
)

# study_id is the study's bibliography key. Comparisons from one study share it.
studies = [
    dict(study_id="kircanski2012", study="Kircanski 2012 (vs. reappraisal)", year=2012, lab="UCLA",
         n1=22, n2=22, d=-0.85, design="between", derivation="extracted",
         note=KIRCANSKI_NOTE),
    dict(study_id="kircanski2012", study="Kircanski 2012 (vs. distraction)", year=2012, lab="UCLA",
         n1=22, n2=22, d=-0.74, design="between", derivation="extracted",
         note=KIRCANSKI_NOTE),
    dict(study_id="kircanski2012", study="Kircanski 2012 (vs. exposure-only)", year=2012, lab="UCLA",
         n1=22, n2=22, d=-0.64, design="between", derivation="extracted",
         note=KIRCANSKI_NOTE),
    dict(study_id="tabibnia2008", study="Tabibnia 2008 (Exp 2: neg-label vs. exposure)", year=2008,
         lab="UCLA", n1=17, n2=15, d=-0.923, design="between",
         derivation="unresolved",
         note="SCR Day 8. The paper reports t(32)=2.61 and gender adjustment for SCR. "
         "Using allocation counts n1=17 and n2=15 as if unadjusted, "
         "the standard independent-groups conversion gives df=30 and signed "
         "d=-0.924582 from the displayed t. The saved d=-0.923 is retained. "
         "The unrounded t and the reason for the df difference are unknown."),
    dict(study_id="niles2015", study="Niles 2015 (SCR-NS, recovery)", year=2015, lab="UCLA",
         n1=20, n2=20, d=-0.691, design="between", derivation="unresolved",
         note="Unresolved. Niles et al. (2015), Table 1 and sections 1.5, 1.6 and 2.2. "
              "Recovery SCR-NS was a count outcome modeled using Poisson regression. "
              "The report does not establish the saved t conversion, d=-0.691 or "
              "20 per arm. These are retained review inputs, not confirmed analysis counts."),
    dict(study_id="plaisted2022", study="Plaisted 2022 (HR recovery, adolescents, RCT)", year=2022,
         lab="Birmingham/Reading/Oxford", n1=27, n2=27, d=-0.220, design="between",
         derivation="extracted",
         note="Post-speech (recovery) HR at 1-week follow-up, affect-label vs. "
         "control, from the Table 2 means/SDs: 90.2 (9.4) vs. 92.2 (8.8), n=27 per "
         "arm. Recovery window chosen to match Niles 2015. Three-arm RCT, N=81; the "
         "positive-coping-statements arm is not part of this contrast. LIMITATION: "
         "arms are not balanced at pre-test (the affect-label arm starts ~3-4 bpm "
         "high). The pretest to one-week change estimate d = -0.49 is descriptive "
         "only. Its standard error requires an unreported pre-post correlation. "
         "The acknowledgements thank M. Craske. This does not establish the "
         "degree of independence between groups."),
    dict(study_id="fitzpatrick2019", study="Fitzpatrick 2019 (SCR, healthy controls)", year=2019,
         lab="Toronto/York", n1=30, n2=30, d=-0.036, design="within",
         derivation="extracted",
         note="Healthy-control emotion-induction SCR, label vs. control, computed "
         "from the Table 3 HC means/SDs averaged over the two script types: label "
         "3.095 vs. control 3.205, pooled SD 3.020, n=30 within-subject. The paper "
         "reports no HC-only inferential test (no post-hoc was run because the "
         "condition x group interaction was n.s.), so this comes from the "
         "descriptives. LIMITATION: SCR here is an overdispersed count per 30 s "
         "epoch (SD > M) which the authors modelled with a negative-binomial GEE "
         "adjusting for baseline SCR, dissociation and alexithymia; an SMD on the "
         "raw descriptives is a crude summary of that model."),
    dict(study_id="matejka2013", study="Matejka 2013 (emotion-verb. vs. fact, neg)", year=2013,
         lab="Berlin", n1=23, n2=23, d=-0.502, design="within",
         derivation="unresolved",
         note="Unresolved. Matejka et al. (2013), Participants and Results. "
              "23 participants contributed SCR. The focus effect F(1,1630)=4.84 "
              "comes from a random-intercept model, not a paired test on 23 scores. "
              "The derivation of the saved participant-level d=-0.502 is unconfirmed."),
]


def _check_design(n1, n2, design):
    if design not in ("between", "within"):
        raise ValueError("design must be 'between' or 'within'")
    if any(not isinstance(n, Integral) or n < 2 for n in (n1, n2)):
        raise ValueError("sample sizes must be integers of at least two")
    if design == "within" and (n1 != n2 or n1 < 3):
        raise ValueError("within-subject contrasts require equal n1 and n2 of at least three")


def hedges_correction(n1, n2, design="between"):
    _check_design(n1, n2, design)
    df_eff = n1 + n2 - 2 if design == "between" else n1 - 1
    return 1 - 3 / (4 * df_eff - 1)


PRIMARY_PAIRED_R = 0.5


def se_d(d, n1, n2, design="between", r=PRIMARY_PAIRED_R):
    """Published standard-error approximation, assuming r=0.5 for paired data."""
    _check_design(n1, n2, design)
    if isinstance(d, bool) or not isinstance(d, Real) or not np.isfinite(d):
        raise ValueError("Cohen's d must be a finite number")
    if design == "between":
        return np.sqrt((n1 + n2) / (n1 * n2) + d**2 / (2 * (n1 + n2)))
    if isinstance(r, bool) or not isinstance(r, Real) or not -1 <= r < 1:
        raise ValueError("within-subject correlation must lie in [-1, 1)")
    n = n1
    return np.sqrt((1 / n + d**2 / (2 * n)) * 2 * (1 - r))


def effect_sizes(rows, *, paired_r=PRIMARY_PAIRED_R):
    """Validate the hand-entered contrasts before computing their weights."""
    labels = set()
    rows = list(rows)
    columns = ("study_id", "study", "year", "lab", "n1", "n2", "d", "design", "derivation", "note")
    for i, row in enumerate(rows, start=1):
        if set(row) != set(columns):
            raise ValueError(f"contrast {i}: expected fields {columns}")
        for field in ("study_id", "study", "lab", "note", "derivation"):
            value = row[field]
            if not isinstance(value, str) or not value.strip() or value.strip() != value:
                raise ValueError(f"contrast {i}: missing or untrimmed {field}")
        if row["derivation"] not in ("extracted", "unresolved", "imputed"):
            raise ValueError(f"contrast {i}: unknown derivation")
        if not isinstance(row["year"], Integral) or not 1000 <= row["year"] <= 9999:
            raise ValueError(f"contrast {i}: expected four-digit year")
        if row["study"].casefold() in labels:
            raise ValueError(f"contrast {i}: duplicate contrast label {row['study']!r}")
        labels.add(row["study"].casefold())
        if row["lab"].casefold() == "ucla" and row["lab"] != "UCLA":
            raise ValueError(f"contrast {i}: use the exact lab label 'UCLA'")
    if not labels:
        raise ValueError("no contrasts provided")
    df = pd.DataFrame(rows, columns=columns)
    if (df.groupby("study_id")[["year", "lab"]].nunique() > 1).any().any():
        raise ValueError("contrasts from the same study must agree on year and lab")
    df["J"] = df.apply(lambda r: hedges_correction(r.n1, r.n2, r.design), axis=1)
    df["g"] = df["d"] * df["J"]
    df["se_g"] = df.apply(lambda r: se_d(r.d, r.n1, r.n2, r.design, r=paired_r) * r.J, axis=1)
    df["var_g"] = df["se_g"] ** 2
    df["w_fixed"] = 1 / df["var_g"]
    df["ci_lo"] = df["g"] - 1.96 * df["se_g"]
    df["ci_hi"] = df["g"] + 1.96 * df["se_g"]
    return df


def _paired_arrays(g, uncertainty, minimum):
    """Reject missing observations, implicit broadcasting and invalid weights."""
    g, uncertainty = np.asarray(g, dtype=float), np.asarray(uncertainty, dtype=float)
    if g.ndim != 1 or g.shape != uncertainty.shape or g.size < minimum:
        raise ValueError(f"expected at least {minimum} paired observations in equal-length vectors")
    if not np.isfinite(g).all() or not np.isfinite(uncertainty).all():
        raise ValueError("effects and uncertainties must be finite")
    if (uncertainty <= 0).any():
        raise ValueError("variances and standard errors must be positive")
    return g, uncertainty


def random_effects(g, var):
    """DerSimonian-Laird random-effects meta-analysis."""
    g, var = _paired_arrays(g, var, minimum=2)
    w_f = 1 / var
    g_f = np.sum(w_f * g) / np.sum(w_f)
    Q = np.sum(w_f * (g - g_f) ** 2)
    k = len(g)
    df_q = k - 1
    C = np.sum(w_f) - np.sum(w_f**2) / np.sum(w_f)
    if not np.isfinite(C) or C <= 0 or not np.isfinite(Q):
        raise ValueError("cannot estimate heterogeneity with these effect sizes and weights")
    tau2 = max(0, (Q - df_q) / C)
    w_r = 1 / (var + tau2)
    g_r = np.sum(w_r * g) / np.sum(w_r)
    se_r = np.sqrt(1 / np.sum(w_r))
    ci_lo = g_r - 1.96 * se_r
    ci_hi = g_r + 1.96 * se_r
    z = g_r / se_r
    p = 2 * stats.norm.sf(abs(z))
    I2 = max(0, (Q - df_q) / Q) * 100 if Q > 0 else 0
    H2 = Q / df_q if df_q > 0 else 1
    # Inverse t implementations can differ in the ninth decimal between SciPy
    # versions. Solve the same tail probability directly for reproducible CSVs.
    # The largest critical value for integer df >= 1 is about 12.71 (df = 1).
    t_crit = brentq(lambda x: stats.t.sf(x, df_q - 1) - .025, 0., 16.,
                    xtol=1e-14) if df_q > 1 else 1.96
    pi_lo = g_r - t_crit * np.sqrt(tau2 + se_r**2)
    pi_hi = g_r + t_crit * np.sqrt(tau2 + se_r**2)
    return dict(g=g_r, se=se_r, ci_lo=ci_lo, ci_hi=ci_hi, z=z, p=p,
                Q=Q, df=df_q, tau2=tau2, I2=I2, H2=H2,
                pi_lo=pi_lo, pi_hi=pi_hi, k=k)


def leave_one_out(df, *, by_study=False):
    """Omit one contrast, or all contrasts from one study, at a time."""
    groups = df["study_id"] if by_study else df["study"]
    loo = []
    for label in groups.unique():
        mask = groups != label
        res = random_effects(df.loc[mask, "g"], df.loc[mask, "var_g"])
        row = dict(omitted=label)
        if by_study:
            row.update(contrasts_removed=len(df) - res["k"], k_remaining=res["k"])
        row.update(g=res["g"], ci_lo=res["ci_lo"], ci_hi=res["ci_hi"])
        loo.append(row)
    return pd.DataFrame(loo)


def _selections(rows):
    """Define each paired correlation and shared-arm selection just once."""
    for paired_r in (0.0, 0.25, PRIMARY_PAIRED_R, 0.75):
        df = effect_sizes(rows, paired_r=paired_r)
        shared = df["study_id"].eq("kircanski2012")
        if shared.sum() != 3 or df.loc[~shared, "study_id"].duplicated().any():
            raise ValueError("review the sensitivity design: expected three Kircanski "
                             "contrasts and one comparison per other study")
        for choice in [None, *df.loc[shared, "study"]]:
            kept = df if choice is None else df.loc[~shared | df["study"].eq(choice)]
            yield paired_r, choice, kept


def assumption_sensitivity(rows):
    """Cross paired-data assumptions with each choice of one shared-arm contrast.

    The all-three rows retain the published independence assumption. The other
    rows keep one comparison per study without estimating a shared-arm covariance.
    """
    rows = list(rows)
    results = []
    for paired_r, choice, kept in _selections(rows):
        fit = random_effects(kept["g"], kept["var_g"])
        reference = paired_r == PRIMARY_PAIRED_R and choice is None
        results.append(dict(
            scenario="primary_reference" if reference else "post_hoc",
            paired_r=paired_r, kircanski_contrast=choice or "all_three",
            studies=kept["study_id"].nunique(), contrasts=fit["k"],
            g=fit["g"], ci_lo=fit["ci_lo"], ci_hi=fit["ci_hi"],
            pi_lo=fit["pi_lo"], pi_hi=fit["pi_hi"],
            I2_percent=fit["I2"], tau2=fit["tau2"],
        ))
    return pd.DataFrame(results)


def assumption_tables(rows):
    """Return the original grid and the post hoc Tabibnia omission check (v1)."""
    rows = list(rows)
    target = "tabibnia2008"
    remaining = [row for row in rows if row["study_id"] != target]
    if len(rows) - len(remaining) != 1:
        raise ValueError("Tabibnia omission v1 requires exactly one tabibnia2008 contrast")
    original = assumption_sensitivity(rows)
    keys = ["paired_r", "kircanski_contrast"]
    full = original.set_index(keys, verify_integrity=True)
    without = assumption_sensitivity(remaining).set_index(keys, verify_integrity=True)
    if (len(full) != 16 or len(without) != 16 or not full.index.isin(without.index).all()
            or not full.studies.eq(6).all() or not without.studies.eq(5).all()):
        raise ValueError("review the Tabibnia omission v1 design: expected 16 paired fits "
                         "with six studies before omission and five after")

    # Align by both scenario keys. Never infer a pair from row order.
    paired = full[["scenario"]].rename(columns={"scenario": "full_scenario"})
    paired["omitted_study_id"] = target
    for field in ("studies", "contrasts", "g", "ci_lo", "ci_hi", "pi_lo", "pi_hi"):
        paired["full_" + field] = full[field]
        paired["without_" + field] = without[field]
        if field not in ("studies", "contrasts"):
            paired["delta_" + field] = without[field] - full[field]
    for interval in ("ci", "pi"):
        for prefix, fit in (("full", full), ("without", without)):
            paired[f"{prefix}_{interval}_includes_zero"] = (
                (fit[interval + "_lo"] <= 0) & (fit[interval + "_hi"] >= 0)
            )
    return original, paired.reset_index()


def _variance_estimates(g, var):
    """Profile intercept-only REML and solve the Paule–Mandel equation.

    This check is for the review's fixed set of contrasts. Compare the REML
    boundary with interior optima, as its score need not be monotone.
    """
    g, var = _paired_arrays(g, var, minimum=2)
    df = len(g) - 1

    def profile(x):
        v = var + x
        w = 1.0 / v
        # Avoid backend-dependent vector dot products in the score roots.
        total = fsum(w)
        delta = g - fsum(w * g) / total
        residual = fsum(w * delta**2)
        # Restricted log likelihood and its derivative, both times two.
        likelihood = -(np.log(v).sum() + np.log(total) + residual)
        score = fsum(w**2 * delta**2) - total + fsum(w**2) / total
        return likelihood, score, residual - df

    # The centered sum of squares bounds both roots from above. In an
    # orthonormal basis of residual contrasts, each squared observation is
    # at most this sum and each covariance eigenvalue is strictly positive.
    upper = float(np.sum((g - g.mean())**2))
    if not np.isfinite(upper):
        raise ValueError("non-finite variance search range")
    if upper == 0:
        return {"REML": 0.0, "PM": 0.0}
    pm = (brentq(lambda x: profile(x)[2], 0, upper, xtol=1e-15)
          if profile(0)[2] > 0 else 0.0)
    candidates = [0.0]
    left, previous = 0.0, profile(0)[1]
    # Bracket each positive-to-negative crossing, with finer spacing near 0.
    for right in upper * np.linspace(0, 1, 257)[1:]**2:
        current = profile(right)[1]
        if previous > 0 >= current:
            candidates.append(brentq(lambda x: profile(x)[1], left, right, xtol=1e-15))
        left, previous = right, current
    reml = max(candidates, key=lambda x: profile(x)[0])
    return {"REML": reml, "PM": pm}


def _estimator_rows(rows):
    rows = list(rows)
    if (len(rows) != 8 or {row["study_id"] for row in rows} != {
            "kircanski2012", "tabibnia2008", "niles2015", "plaisted2022",
            "fitzpatrick2019", "matejka2013"}):
        raise ValueError("review the estimator grid before changing the six-study sample")
    return rows


def _mean_intervals(frame):
    """Refit the three estimators and confidence intervals on exactly these rows."""
    g, v = frame.g.to_numpy(), frame.var_g.to_numpy()
    k = len(frame)
    single = frame.study_id.nunique() == k
    if single:
        critical = brentq(lambda x: stats.t.sf(x, k-1) - .025, 0., 16., xtol=1e-14)
    estimates = {"DL": random_effects(g, v)["tau2"], **_variance_estimates(g, v)}
    fits = {}
    for method, tau2 in estimates.items():
        w = 1.0 / (v + tau2)
        mean = np.sum(w * g) / w.sum()
        se = np.sqrt(1 / w.sum())
        record = dict(g=mean, tau2=tau2, ci_lo=mean - 1.96*se, ci_hi=mean + 1.96*se)
        # These t intervals would count a shared arm repeatedly.
        # Leave them blank unless there is one effect per study.
        if single:
            q = np.sum(w * (g - mean)**2) / (k - 1)
            hk = critical * se * np.sqrt(q)
            mkh = critical * se * np.sqrt(max(1., q))
            record.update(q=q, hk_lo=mean - hk, hk_hi=mean + hk,
                          mkh_lo=mean - mkh, mkh_hi=mean + mkh)
        fits[method] = record
    return fits


def estimator_intervals(rows):
    """Compare the mean's uncertainty for 32 fixed selections and three estimators."""
    results = []
    for paired_r, choice, selected in _selections(_estimator_rows(rows)):
        for label, frame in (("included", selected),
                             ("omitted", selected.loc[selected.study_id != "tabibnia2008"])):
            k, count = len(frame), frame.study_id.nunique()
            if count != (6 if label == "included" else 5) or k != count + (2 if choice is None else 0):
                raise ValueError("unexpected study or contrast count in estimator grid")
            for method, fit in _mean_intervals(frame).items():
                results.append(dict(paired_r=paired_r, kircanski_contrast=choice or "all_three",
                                    tabibnia=label, method=method, studies=count, contrasts=k, **fit))
    return pd.DataFrame(results)


def source_sensitivity(rows):
    """Refit all combinations of three unresolved extractions, with one row per study."""
    rows = _estimator_rows(rows)
    flags = ("tabibnia2008", "niles2015", "matejka2013")
    unresolved = [r["study_id"] for r in rows if r["derivation"] == "unresolved"]
    if sorted(unresolved) != sorted(flags):
        raise ValueError("review the source sensitivity design when an extraction changes")
    out = []
    for paired_r, choice, selected in _selections(rows):
        if choice is None:
            continue
        for states in product(("included", "omitted"), repeat=len(flags)):
            drop = [study for study, state in zip(flags, states) if state == "omitted"]
            frame = selected.loc[~selected.study_id.isin(drop)]
            n = 6 - len(drop)
            if len(frame) != n or frame.study_id.nunique() != n:
                raise ValueError("expected one contrast per retained study")
            for method, fit in _mean_intervals(frame).items():
                out.append(dict(paired_r=paired_r, kircanski_contrast=choice,
                                **dict(zip(flags, states)), method=method,
                                studies=n, contrasts=n, **fit))
    return pd.DataFrame(out)


def study_influence(rows):
    """Pair each single-comparison, six-study fit with all six whole-study refits."""
    results = []
    for paired_r, choice, selected in _selections(_estimator_rows(rows)):
        if choice is None:
            continue
        full = _mean_intervals(selected)
        for study_id in selected.study_id:
            kept = selected.loc[selected.study_id != study_id]
            if len(selected) != 6 or len(kept) != 5 or kept.study_id.nunique() != 5:
                raise ValueError("influence v1 requires one comparison per study")
            for method, reduced in _mean_intervals(kept).items():
                original = full[method]
                record = dict(paired_r=paired_r, kircanski_contrast=choice, method=method,
                              omitted_study_id=study_id,
                              full_studies=selected.study_id.nunique(), without_studies=kept.study_id.nunique(),
                              full_contrasts=len(selected), without_contrasts=len(kept),
                              full_g=original["g"], without_g=reduced["g"],
                              delta_g=reduced["g"] - original["g"])
                for key in ("tau2", "q", "ci_lo", "ci_hi", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi"):
                    record["full_" + key] = original[key]
                    record["without_" + key] = reduced[key]
                results.append(record)
    return pd.DataFrame(results)


def eggers_test(g, se):
    """Test the intercept in the unweighted regression of g/SE on 1/SE.

    This diagnostic is exploratory. Standardized mean differences can correlate
    with their own standard errors, and several contrasts share an arm.
    """
    g, se = _paired_arrays(g, se, minimum=3)
    snd = g / se
    precision = 1 / se
    if np.ptp(precision) == 0:
        raise ValueError("Egger regression requires variation in precision")
    fit = stats.linregress(precision, snd)
    if not np.isfinite(fit.intercept_stderr) or fit.intercept_stderr <= 0:
        raise ValueError("Egger regression requires a positive, finite intercept standard error")
    # linregress.pvalue tests the slope. Funnel asymmetry uses the intercept.
    t = fit.intercept / fit.intercept_stderr
    df = len(g) - 2
    return dict(intercept=fit.intercept, se=fit.intercept_stderr, t=t, df=df,
                p=2 * stats.t.sf(abs(t), df), slope=fit.slope)


def format_p(p):
    return "p < 0.0001" if p < 0.0001 else f"p = {p:.4f}"


def main():
    df = effect_sizes(studies)
    primary = random_effects(df["g"], df["var_g"])
    is_ucla = df["lab"] == "UCLA"
    ucla = random_effects(df.loc[is_ucla, "g"], df.loc[is_ucla, "var_g"])
    indep = random_effects(df.loc[~is_ucla, "g"], df.loc[~is_ucla, "var_g"])
    loo_df = leave_one_out(df)
    study_loo_df = leave_one_out(df, by_study=True)
    assumptions, omission = assumption_tables(studies)
    egger = eggers_test(df["g"], df["se_g"])
    egger_report = (f"Egger's intercept = {egger['intercept']:.3f}, SE = {egger['se']:.3f}, "
                    f"t({egger['df']}) = {egger['t']:.3f}, {format_p(egger['p'])}")
    caveat = ("Exploratory only. Few studies, shared comparisons and correlations between "
              "standardized mean differences and their standard errors limit interpretation. "
              "This result cannot establish publication bias.")
    sensitivity = (f"Leave one study out: pooled g range [{study_loo_df.g.min():.3f}, "
                   f"{study_loo_df.g.max():.3f}]")

    print("=" * 72)
    print("RANDOM-EFFECTS META-ANALYSIS: AFFECT LABELING ON PERIPHERAL PHYSIOLOGY")
    print("=" * 72)
    print(f"\n{len(df)} contrasts from {len(study_loo_df)} studies, treated as independent")
    print("-" * 72)
    print(df[["study", "n1", "n2", "design", "g", "se_g", "ci_lo", "ci_hi"]].round(3).to_string(index=False))

    print("\n" + "=" * 72)
    print("PRIMARY ANALYSIS (random-effects, DerSimonian-Laird)")
    print("=" * 72)
    print(f"  Pooled g       = {primary['g']:.3f}  95% CI [{primary['ci_lo']:.3f}, {primary['ci_hi']:.3f}]")
    print(f"  z              = {primary['z']:.3f}, {format_p(primary['p'])}")
    print(f"  Heterogeneity  : Q({primary['df']}) = {primary['Q']:.2f}, "
          f"tau^2 = {primary['tau2']:.4f}, I^2 = {primary['I2']:.1f}%")
    print(f"  95% prediction interval [{primary['pi_lo']:.3f}, {primary['pi_hi']:.3f}]")

    print("\n" + "-" * 72)
    print(f"SENSITIVITY: UCLA Lieberman/Craske axis only (k = {ucla['k']})")
    print("-" * 72)
    print(f"  Pooled g = {ucla['g']:.3f}  95% CI [{ucla['ci_lo']:.3f}, {ucla['ci_hi']:.3f}]")
    print(f"  I^2 = {ucla['I2']:.1f}%, tau^2 = {ucla['tau2']:.4f}")

    print("\n" + "-" * 72)
    print(f"SENSITIVITY: Other laboratories (k = {indep['k']})")
    print("-" * 72)
    print(f"  Pooled g = {indep['g']:.3f}  95% CI [{indep['ci_lo']:.3f}, {indep['ci_hi']:.3f}]")
    print(f"  I^2 = {indep['I2']:.1f}%, tau^2 = {indep['tau2']:.4f}")

    print("\n" + "-" * 72)
    print(sensitivity)
    print("EXPLORATORY FUNNEL ASYMMETRY DIAGNOSTIC")
    print("-" * 72)
    print(egger_report)
    print(caveat)

    outdir = Path(__file__).resolve().parent
    # Preserve the two original CSV schemas alongside the study-level analysis.
    df.drop(columns="study_id").to_csv(outdir / "extracted_effect_sizes.csv", index=False, lineterminator="\n")
    loo_df.to_csv(outdir / "leave_one_out.csv", index=False, lineterminator="\n")
    study_loo_df.to_csv(outdir / "leave_one_study_out.csv", index=False, lineterminator="\n")
    assumptions.to_csv(outdir / "assumption_sensitivity.csv", index=False,
                       float_format="%.12g", lineterminator="\n")
    omission.to_csv(outdir / "tabibnia_omission_v1.csv", index=False,
                    float_format="%.12g", lineterminator="\n")
    # Fixed decimal places give every endpoint the same absolute precision
    # even when it is near zero. Keep the correlation keys as in the other grids.
    # One omission endpoint lies close to a 12th-place rounding boundary.
    # Use 11 places in the new file to tolerate differences among platforms.
    for name, table, precision in (
            ("estimator_intervals_v1.csv", estimator_intervals(studies), "%.12f"),
            ("study_influence_v1.csv", study_influence(studies), "%.11f"),
            ("source_sensitivity_v1.csv", source_sensitivity(studies), "%.10f")):
        table["paired_r"] = table["paired_r"].map(lambda x: f"{x:g}")
        table.to_csv(outdir / name, index=False, float_format=precision, lineterminator="\n")
    with open(outdir / "results_summary.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("RANDOM-EFFECTS META-ANALYSIS - AFFECT LABELING / PHYSIOLOGY\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"k = {len(df)} contrasts from {len(study_loo_df)} studies, treated as independent\n")
        f.write(f"Pooled g = {primary['g']:.3f} [95% CI {primary['ci_lo']:.3f}, {primary['ci_hi']:.3f}]\n")
        f.write(f"z = {primary['z']:.3f}, {format_p(primary['p'])}\n")
        f.write(f"Q({primary['df']}) = {primary['Q']:.2f}, tau^2 = {primary['tau2']:.4f}, I^2 = {primary['I2']:.1f}%\n")
        f.write(f"95% prediction interval [{primary['pi_lo']:.3f}, {primary['pi_hi']:.3f}]\n\n")
        f.write(f"UCLA-only pooled g = {ucla['g']:.3f} [{ucla['ci_lo']:.3f}, {ucla['ci_hi']:.3f}], k = {ucla['k']}\n")
        f.write(f"Other laboratories pooled g = {indep['g']:.3f} [{indep['ci_lo']:.3f}, {indep['ci_hi']:.3f}], k = {indep['k']}\n")
        f.write(f"{sensitivity}\n\n{egger_report}\n{caveat}\n")
    plot_results(df, primary, outdir.parent / "figures")
    print("\n[OK] Wrote CSVs, results summary, and forest+funnel figures.")


def plot_results(df, primary, figures):
    # A Figure does not open windows or require an interactive display.
    from matplotlib.figure import Figure

    figures.mkdir(exist_ok=True)
    # Suppress wall-clock timestamps so reruns in the same environment agree.
    pdf_metadata = {"CreationDate": None}
    # Forest plot
    fig = Figure(figsize=(10, 6.5))
    ax = fig.subplots()
    y = np.arange(len(df))[::-1]
    ax.errorbar(df["g"], y,
                xerr=[df["g"] - df["ci_lo"], df["ci_hi"] - df["g"]],
                fmt="s", color="black", capsize=3, markersize=6)
    ax.axvline(0, color="gray", linewidth=0.8, linestyle="--")
    ax.axvline(primary["g"], color="firebrick", linewidth=1.2)
    y_pool = -1
    ax.plot([primary["ci_lo"], primary["g"], primary["ci_hi"], primary["g"], primary["ci_lo"]],
            [y_pool, y_pool + 0.3, y_pool, y_pool - 0.3, y_pool],
            color="firebrick", linewidth=1.4)
    ax.fill([primary["ci_lo"], primary["g"], primary["ci_hi"], primary["g"]],
            [y_pool, y_pool + 0.3, y_pool, y_pool - 0.3],
            color="firebrick", alpha=0.5)
    ax.set_yticks(np.concatenate([y, [y_pool]]))
    labels = list(df["study"]) + [f"RE pooled (k={len(df)})"]
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("Hedges' g  (negative = lower arousal with affect labeling)")
    ax.set_title("Forest plot: affect labeling vs. control on peripheral physiology", fontsize=11)
    ax.set_xlim(-2.0, 1.2)
    for yi, (_, row) in zip(y, df.iterrows()):
        ax.text(1.31, yi, f"{row['g']:+.2f} [{row['ci_lo']:+.2f}, {row['ci_hi']:+.2f}]",
                va="center", fontsize=8, family="monospace")
    ax.text(1.31, y_pool,
            f"{primary['g']:+.2f} [{primary['ci_lo']:+.2f}, {primary['ci_hi']:+.2f}]",
            va="center", fontsize=8, family="monospace", color="firebrick", weight="bold")
    fig.tight_layout()
    fig.savefig(figures / "forest_plot.png", dpi=200, bbox_inches="tight")
    fig.savefig(figures / "forest_plot.pdf", bbox_inches="tight", metadata=pdf_metadata)

    # Funnel plot
    fig = Figure(figsize=(7, 6))
    ax = fig.subplots()
    ax.scatter(df["g"], df["se_g"], color="black", s=40)
    ax.axvline(primary["g"], color="firebrick", linestyle="--", linewidth=1)
    se_max = df["se_g"].max() * 1.15
    se_range = np.linspace(0, se_max, 100)
    ax.plot(primary["g"] - 1.96 * se_range, se_range, color="gray", linewidth=0.8)
    ax.plot(primary["g"] + 1.96 * se_range, se_range, color="gray", linewidth=0.8)
    ax.invert_yaxis()
    ax.set_xlabel("Hedges' g")
    ax.set_ylabel("Standard error")
    ax.set_title("Funnel plot")
    fig.tight_layout()
    fig.savefig(figures / "funnel_plot.png", dpi=200, bbox_inches="tight")
    fig.savefig(figures / "funnel_plot.pdf", bbox_inches="tight", metadata=pdf_metadata)


if __name__ == "__main__":
    main()
