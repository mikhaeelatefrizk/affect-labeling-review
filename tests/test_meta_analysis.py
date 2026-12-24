"""Offline numerical, input-validation and regeneration checks."""

import csv
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from math import fsum, sqrt
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy import stats


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "meta-analysis" / "run_meta_analysis.py"
spec = spec_from_file_location("run_meta_analysis", SCRIPT)
analysis = module_from_spec(spec)
spec.loader.exec_module(analysis)


class MetaAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.df = analysis.effect_sizes(analysis.studies)

    def test_correction_and_paired_assumption(self):
        self.assertAlmostEqual(analysis.hedges_correction(22, 22), 1 - 3 / 167)
        self.assertAlmostEqual(analysis.hedges_correction(30, 30, "within"), 1 - 3 / 115)
        self.assertAlmostEqual(analysis.se_d(0, 10, 20) ** 2, .15)
        self.assertAlmostEqual(analysis.se_d(0, 10, 10, "within") ** 2, .1)
        self.assertAlmostEqual(analysis.se_d(0, 10, 10, "within", r=0) ** 2, .2)

    def test_manuscript_table_one_rounds_each_contrast_directly(self):
        text = (ROOT / "manuscript/manuscript.md").read_text(encoding="utf-8")
        header = "| Study | Outcome | Comparison | Design | n_AL | n_ctrl | g | 95% CI |"
        self.assertEqual(text.count(header), 1)
        table = text.split(header)[1].strip().split("\n\n")[0].splitlines()[1:]
        self.assertEqual(len(table), len(self.df))
        for line, effect in zip(table, self.df.itertuples()):
            with self.subTest(contrast=effect.study):
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                self.assertEqual(len(cells), 8)
                self.assertEqual(cells[0].split(" (")[0], effect.study.split(" (")[0])
                self.assertEqual("unresolved" in cells[0], effect.derivation == "unresolved")
                if effect.study_id == "kircanski2012":
                    self.assertIn(f"({cells[2].removeprefix('AL ')})", effect.study)
                self.assertEqual(cells[3:6], [effect.design, str(effect.n1), str(effect.n2)])
                self.assertEqual(cells[6].replace("−", "-"), f"{effect.g:.2f}")
                interval = f"[{effect.ci_lo:+.2f}, {effect.ci_hi:+.2f}]"
                self.assertEqual(cells[7].replace("−", "-"), interval)

    def test_tabibnia_note_distinguishes_displayed_and_retained_values(self):
        row, = self.df.loc[self.df.study_id.eq("tabibnia2008")].itertuples()
        displayed = -2.61 * np.sqrt(1 / row.n1 + 1 / row.n2)
        self.assertIn("t(32)=2.61", row.note)
        self.assertIn(f"df={row.n1 + row.n2 - 2}", row.note)
        self.assertIn(f"d={displayed:.6f}", row.note)
        self.assertEqual(row.d, -.923)
        self.assertIn(f"saved d={row.d:.3f}", row.note)
        self.assertNotEqual(round(displayed, 3), row.d)

    def test_invalid_contrasts_fail_before_weighting(self):
        first = analysis.studies[0]
        for changes in (dict(n1=0), dict(n2=2.5), dict(d=np.nan), dict(d=np.inf),
                        dict(design="paired"), dict(design="within", n2=21),
                        dict(lab="ucla"), dict(lab=""), dict(derivation=""),
                        dict(study_id=""), dict(unknown_column=True)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                analysis.effect_sizes([{**first, **changes}])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analysis.effect_sizes([first, first])
        with self.assertRaisesRegex(ValueError, "same study"):
            analysis.effect_sizes([first, {**analysis.studies[1], "lab": "Berlin"}])
        for r in (-1.1, 1, np.nan):
            with self.subTest(r=r), self.assertRaises(ValueError):
                analysis.se_d(1, 20, 20, "within", r=r)

    def test_bad_vectors_do_not_broadcast_or_drop_missing_values(self):
        for g, v in (([], []), ([1], [1]), ([1, 2], [1]), ([[1], [2]], [1, 1]),
                     ([1, np.nan], [1, 1]), ([1, 2], [1, np.inf]),
                     ([1, 2], [0, 1]), ([1, 2], [1, -1])):
            with self.subTest(g=g, v=v), self.assertRaises(ValueError):
                analysis.random_effects(g, v)

    def test_equal_variances_by_hand(self):
        # Q = 4 + 0 + 4, C = 3 - 3/3. Each random weight becomes 1/4.
        result = analysis.random_effects([1, 3, 5], [1, 1, 1])
        self.assertEqual(result["Q"], 8)
        self.assertEqual(result["tau2"], 3)
        self.assertEqual(result["I2"], 75)
        self.assertAlmostEqual(result["g"], 3)
        self.assertAlmostEqual(result["se"] ** 2, 4 / 3)
        # For k=3 the prediction interval uses Student t with 1 df.
        self.assertAlmostEqual(result["pi_hi"], 3 + 12.7062047364 * np.sqrt(3 + 4 / 3))

    def test_prediction_limits_use_the_same_tail_across_study_counts(self):
        for k in (3, 4, 6, 8):
            with self.subTest(k=k):
                fit = analysis.random_effects(np.arange(k), np.ones(k))
                scale = np.sqrt(fit["tau2"] + fit["se"] ** 2)
                for limit in ("pi_lo", "pi_hi"):
                    critical = abs(fit[limit] - fit["g"]) / scale
                    self.assertAlmostEqual(stats.t.sf(critical, k - 2), .025, places=14)

    def test_homogeneous_contrasts_and_small_tail_probability(self):
        result = analysis.random_effects([8, 8, 8], [1, 1, 1])
        self.assertEqual(result["Q"], 0)
        self.assertEqual(result["I2"], 0)
        self.assertEqual(result["tau2"], 0)
        self.assertGreater(result["p"], 0)
        self.assertEqual(analysis.format_p(result["p"]), "p < 0.0001")

    def test_variance_boundaries_and_equal_precision(self):
        for y, v, expected in (([2, 2, 2], [1, 1, 1], 0),
                               ([1, 1.1, 1.2], [1, 1, 1], 0),
                               ([-2, 0, 2], [1, 1, 1], 3)):
            for name, variance in analysis._variance_estimates(y, v).items():
                with self.subTest(method=name, effects=y):
                    self.assertAlmostEqual(variance, expected, places=12)
        with self.assertRaises(ValueError):
            analysis._variance_estimates([1, 2], [0, 1])
        with self.assertRaisesRegex(ValueError, "six-study"):
            analysis.estimator_intervals(analysis.studies[:-1])

    def test_intervals_have_uniform_absolute_precision(self):
        with (SCRIPT.parent / "estimator_intervals_v1.csv").open(encoding="utf-8", newline="") as f:
            saved = list(csv.DictReader(f))
        self.assertEqual(len(saved), 96)
        for row in saved:
            self.assertIn(row["paired_r"], ("0", "0.25", "0.5", "0.75"))
            for field in ("g", "tau2", "ci_lo", "ci_hi", "q", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi"):
                if row["kircanski_contrast"] == "all_three" and field in ("q", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi"):
                    self.assertEqual(row[field], "")
                else:
                    self.assertRegex(row[field], r"^-?[0-9]+[.][0-9]{12}$")

    def test_estimator_grid_against_independent_contrasts(self):
        # Work in differences from the final observation. This eliminates
        # the common mean without using the production profile score.
        results = analysis.estimator_intervals(analysis.studies)
        keys = ["paired_r", "kircanski_contrast", "tabibnia", "method"]
        self.assertEqual(len(results), 96)
        self.assertFalse(results.duplicated(keys).any())
        counts = {"included": [0, 0, 0], "omitted": [0, 0, 0]}
        studies = self.df
        shared = studies.study_id == "kircanski2012"
        for row in results.itertuples():
            keep = (~shared | (row.kircanski_contrast == "all_three")
                    | (studies.study == row.kircanski_contrast))
            if row.tabibnia == "omitted":
                keep &= studies.study_id != "tabibnia2008"
            subset = studies.loc[keep]
            y = subset.g.to_numpy()
            variances = subset.var_g.to_numpy() * np.where(
                subset.design == "within", 2 * (1 - row.paired_r), 1)
            self.assertIn(row.paired_r, (0, .25, .5, .75))
            self.assertIn(row.kircanski_contrast, ["all_three", *studies.loc[shared, "study"]])
            self.assertIn(row.method, ("DL", "PM", "REML"))
            self.assertIn(row.tabibnia, counts)
            self.assertEqual(row.studies, subset.study_id.nunique())
            self.assertEqual(row.contrasts, len(y))
            self.assertGreaterEqual(row.tau2, 0)
            df = len(y) - 1
            matrix = np.eye(df) + np.ones((df, df))
            cov = np.diag(variances[:-1]) + variances[-1]
            diff = y[:-1] - y[-1]
            weighted = np.linalg.solve(cov + row.tau2 * matrix, diff)
            residual = diff @ weighted
            if row.method == "PM":
                if row.tau2 > 0:
                    self.assertAlmostEqual(residual, df, places=10)
                else:
                    self.assertLessEqual(residual, df + 1e-10)
            elif row.method == "REML":
                def loss(tau2):
                    matrix_v = cov + tau2 * matrix
                    return (np.linalg.slogdet(matrix_v)[1]
                            + diff @ np.linalg.solve(matrix_v, diff))

                # Check both sides near the chosen point and across the
                # full search range, including the zero-variance boundary.
                probes = [0, max(0, row.tau2 - 1e-5), row.tau2 + 1e-5,
                          *np.linspace(0, np.sum((y - y.mean())**2), 101)]
                self.assertLessEqual(loss(row.tau2), min(map(loss, probes)) + 1e-12)
            else:
                base = np.linalg.solve(cov, diff)
                scale = np.trace(np.linalg.solve(cov, matrix))
                self.assertAlmostEqual(row.tau2, max(0, (diff @ base - df) / scale), places=12)
            w = 1 / (variances + row.tau2)
            center = np.average(y, weights=w)
            self.assertAlmostEqual(row.g, center)
            self.assertAlmostEqual(row.ci_lo, center - 1.96 / sqrt(sum(w)))
            self.assertAlmostEqual(row.ci_hi, center + 1.96 / sqrt(sum(w)))
            if row.contrasts != row.studies:
                self.assertTrue(np.isnan([row.q, row.hk_lo, row.hk_hi, row.mkh_lo, row.mkh_hi]).all())
                continue
            q = residual / df
            self.assertAlmostEqual(row.q, q)
            for prefix, factor in (("hk", q), ("mkh", max(1, q))):
                margin = stats.t.ppf(.975, df) * sqrt(factor / sum(w))
                self.assertAlmostEqual(getattr(row, prefix + "_lo"), center - margin, places=8)
                self.assertAlmostEqual(getattr(row, prefix + "_hi"), center + margin, places=8)
            for i, prefix in enumerate(("ci", "hk", "mkh")):
                if getattr(row, prefix + "_lo") <= 0 <= getattr(row, prefix + "_hi"):
                    counts[row.tabibnia][i] += 1
        self.assertEqual(counts, {"included": [0, 0, 0], "omitted": [0, 20, 28]})

    def test_primary_and_subgroup_regression(self):
        result = analysis.random_effects(self.df.g, self.df.var_g)
        self.assertEqual(result["k"], 8)
        self.assertAlmostEqual(result["g"], -0.4934419094076872)
        self.assertAlmostEqual(result["tau2"], 0.04036863991603074)
        self.assertAlmostEqual(result["ci_lo"], -0.728405568112987)
        self.assertAlmostEqual(result["ci_hi"], -0.2584782507023874)
        self.assertAlmostEqual(result["pi_lo"], -1.066, places=3)
        self.assertAlmostEqual(result["pi_hi"], 0.079, places=3)
        self.assertAlmostEqual(result["p"], 3.852502275981659e-05, places=10)
        for is_ucla, k, expected in ((True, 5, -.745), (False, 3, -.227)):
            group = self.df[(self.df.lab == "UCLA") == is_ucla]
            estimate = analysis.random_effects(group.g, group.var_g)
            self.assertEqual(estimate["k"], k)
            self.assertAlmostEqual(estimate["g"], expected, places=3)

    def test_study_omission_excludes_all_related_comparisons(self):
        contrasts = analysis.leave_one_out(self.df)
        studies = analysis.leave_one_out(self.df, by_study=True).set_index("omitted")
        self.assertEqual(len(contrasts), 8)
        self.assertEqual(len(studies), 6)
        self.assertEqual(studies.contrasts_removed.sum(), 8)
        self.assertAlmostEqual(contrasts.g.iloc[0], -0.45038086969668367)
        self.assertEqual(studies.loc["kircanski2012", "contrasts_removed"], 3)
        self.assertEqual(studies.loc["kircanski2012", "k_remaining"], 5)
        self.assertAlmostEqual(studies.loc["kircanski2012", "g"], -0.38756047564537993)
        self.assertAlmostEqual(studies.loc["fitzpatrick2019", "g"], contrasts.g.iloc[6])
        with (ROOT / "data/screening/included_papers.csv").open(encoding="utf-8", newline="") as f:
            keys = {row["bibtex_key"] for row in csv.DictReader(f)}
        self.assertTrue(set(studies.index) <= keys)

    def test_paired_r_changes_only_paired_variances_and_weights(self):
        paired = self.df.design.eq("within")
        self.assertEqual(set(self.df.loc[paired, "study_id"]), {"fitzpatrick2019", "matejka2013"})
        for r in (0, .25, .5, .75):
            with self.subTest(r=r):
                fit = analysis.effect_sizes(analysis.studies, paired_r=r)
                np.testing.assert_array_equal(fit.g, self.df.g)
                np.testing.assert_array_equal(fit.var_g[~paired], self.df.var_g[~paired])
                scale = (1 - r) / (1 - .5)
                np.testing.assert_allclose(fit.var_g[paired], self.df.var_g[paired] * scale)
                np.testing.assert_allclose(fit.w_fixed[paired], self.df.w_fixed[paired] / scale)

    def test_post_hoc_grid_keeps_every_study_and_exact_named_comparator(self):
        # Reverse order to catch selection by hard-coded row number.
        grid = analysis.assumption_sensitivity(reversed(analysis.studies))
        shared = self.df.study_id.eq("kircanski2012")
        choices = ["all_three", *self.df.loc[shared, "study"]]
        expected = [(r, label) for r in (0, .25, .5, .75) for label in choices]
        self.assertCountEqual(zip(grid.paired_r, grid.kircanski_contrast), expected)
        for row in grid.itertuples():
            label = row.kircanski_contrast
            with self.subTest(r=row.paired_r, choice=label):
                reference = (row.paired_r, label) == (.5, "all_three")
                self.assertEqual(row.scenario, "primary_reference" if reference else "post_hoc")
                kept = self.df if label == "all_three" else self.df[~shared | self.df.study.eq(label)]
                self.assertEqual(row.studies, 6)
                self.assertEqual(row.contrasts, 8 if label == "all_three" else 6)
                # Start from the original variances and scale only the paired rows.
                scale = np.where(kept.design.eq("within"), 2 * (1 - row.paired_r), 1)
                fit = analysis.random_effects(kept.g, kept.var_g * scale)
                for name in ("g", "ci_lo", "ci_hi", "pi_lo", "pi_hi", "tau2"):
                    self.assertAlmostEqual(getattr(row, name), fit[name], places=10)
                self.assertAlmostEqual(row.I2_percent, fit["I2"], places=10)

    def test_unexpected_shared_structure_requires_review(self):
        extra = {**analysis.studies[-1], "study": "Second comparison from the same study"}
        for rows in (analysis.studies[1:], [*analysis.studies, extra]):
            with self.subTest(n=len(rows)), self.assertRaisesRegex(ValueError, "sensitivity design"):
                analysis.assumption_sensitivity(rows)

    def test_tabibnia_pairs_against_saved_grid_and_scalar_refits(self):
        with (SCRIPT.parent / "assumption_sensitivity.csv").open(encoding="utf-8", newline="") as f:
            saved = {(float(r["paired_r"]), r["kircanski_contrast"]): r for r in csv.DictReader(f)}
        _, pairs = analysis.assumption_tables(reversed(analysis.studies))
        self.assertEqual(len(pairs), 16)
        self.assertCountEqual(zip(pairs.paired_r, pairs.kircanski_contrast), saved.keys())
        for row in pairs.itertuples():
            key = (row.paired_r, row.kircanski_contrast)
            with self.subTest(key=key):
                self.assertEqual(row.full_scenario, saved[key]["scenario"])
                self.assertEqual(row.omitted_study_id, "tabibnia2008")
                self.assertEqual((row.full_studies, row.without_studies), (6, 5))
                self.assertEqual(row.full_contrasts, int(saved[key]["contrasts"]))
                # Rebuild the five-study fit with scalar sums, independent of
                # the production fitter, starting with the original variances.
                kept = [(r.g, r.var_g * (2 * (1 - row.paired_r) if r.design == "within" else 1))
                        for r in self.df.itertuples() if r.study_id != "tabibnia2008"
                        and (r.study_id != "kircanski2012" or key[1] in ("all_three", r.study))]
                k = len(kept)
                self.assertEqual(row.without_contrasts, k)
                self.assertEqual(row.full_contrasts - k, 1)
                total = fsum(1 / v for _, v in kept)
                fixed = fsum(g / v for g, v in kept) / total
                q = fsum((g - fixed) ** 2 / v for g, v in kept)
                c = total - fsum(1 / v**2 for _, v in kept) / total
                tau2 = max(0, (q - (k - 1)) / c)
                weight = fsum(1 / (v + tau2) for _, v in kept)
                mean = fsum(g / (v + tau2) for g, v in kept) / weight
                self.assertAlmostEqual(row.without_g, mean, places=11)
                for side, sign in (("lo", -1), ("hi", 1)):
                    ci = getattr(row, "without_ci_" + side)
                    pi = getattr(row, "without_pi_" + side)
                    self.assertAlmostEqual(ci, mean + sign * 1.96 / sqrt(weight), places=11)
                    quantile = sign * (pi - mean) / sqrt(tau2 + 1 / weight)
                    self.assertAlmostEqual(stats.t.sf(quantile, k - 2), .025, places=11)
                for field in ("g", "ci_lo", "ci_hi", "pi_lo", "pi_hi"):
                    full = getattr(row, "full_" + field)
                    self.assertAlmostEqual(full, float(saved[key][field]), places=10)
                    self.assertAlmostEqual(getattr(row, "delta_" + field),
                                           getattr(row, "without_" + field) - full, places=11)
                for name in ("full_ci", "without_ci", "full_pi", "without_pi"):
                    includes = getattr(row, name + "_lo") <= 0 <= getattr(row, name + "_hi")
                    self.assertEqual(getattr(row, name + "_includes_zero"), includes)

    def test_tabibnia_reference_matches_earlier_whole_study_omission(self):
        with (SCRIPT.parent / "leave_one_study_out.csv").open(encoding="utf-8", newline="") as f:
            original, = (r for r in csv.DictReader(f) if r["omitted"] == "tabibnia2008")
        with (SCRIPT.parent / "tabibnia_omission_v1.csv").open(encoding="utf-8", newline="") as f:
            pairs = list(csv.DictReader(f))
        reference, = (r for r in pairs if r["full_scenario"] == "primary_reference")
        for field in ("g", "ci_lo", "ci_hi"):
            self.assertAlmostEqual(float(reference["without_" + field]), float(original[field]), places=10)
        changed = [(r["paired_r"], r["kircanski_contrast"]) for r in pairs
                   if r["full_pi_includes_zero"] != r["without_pi_includes_zero"]]
        self.assertEqual(changed, [("0.25", "all_three")])

    def test_tabibnia_omission_rejects_missing_or_repeated_target(self):
        target, = (r for r in analysis.studies if r["study_id"] == "tabibnia2008")
        for rows in ([r for r in analysis.studies if r != target], [*analysis.studies, target]):
            with self.subTest(n=len(rows)), self.assertRaisesRegex(ValueError, "exactly one tabibnia2008"):
                analysis.assumption_tables(rows)

    def test_tabibnia_pairs_by_keys_and_counts_zero_endpoints(self):
        full = analysis.assumption_sensitivity(analysis.studies)
        reduced = analysis.assumption_sensitivity(
            r for r in analysis.studies if r["study_id"] != "tabibnia2008"
        )
        # Synthetic boundary cases and a reversed refit order, without changing inputs.
        reduced.loc[0, "ci_hi"] = 0.0
        reduced.loc[1, "pi_lo"] = 0.0
        backwards = reduced.iloc[::-1].reset_index(drop=True)
        with patch.object(analysis, "assumption_sensitivity", side_effect=[full, backwards]):
            _, pairs = analysis.assumption_tables(analysis.studies)
        np.testing.assert_array_equal(pairs.without_g, reduced.g)
        self.assertTrue(pairs.without_ci_includes_zero.iloc[0])
        self.assertTrue(pairs.without_pi_includes_zero.iloc[1])
        backwards.loc[0, "kircanski_contrast"] = "unexpected comparison"
        with patch.object(analysis, "assumption_sensitivity", side_effect=[full, backwards]):
            with self.assertRaisesRegex(ValueError, "16 paired fits"):
                analysis.assumption_tables(analysis.studies)

    def test_egger_reports_intercept_test_against_independent_ols(self):
        # Reconstruct both coefficients and their covariance without linregress.
        g, se = self.df.g.to_numpy(), self.df.se_g.to_numpy()
        x = np.column_stack([np.ones(len(g)), 1 / se])
        y = g / se
        beta = np.linalg.lstsq(x, y, rcond=None)[0]
        residual = y - x @ beta
        covariance = np.linalg.inv(x.T @ x) * (residual @ residual) / (len(g) - 2)
        t = beta / np.sqrt(np.diag(covariance))
        p = 2 * stats.t.sf(np.abs(t), len(g) - 2)
        result = analysis.eggers_test(g, se)
        self.assertAlmostEqual(result["intercept"], beta[0])
        self.assertAlmostEqual(result["se"], np.sqrt(covariance[0, 0]))
        self.assertAlmostEqual(result["t"], t[0])
        self.assertEqual(result["df"], 6)
        self.assertAlmostEqual(result["p"], p[0])
        self.assertAlmostEqual(result["p"], .00520591373409, places=10)
        self.assertAlmostEqual(p[1], .04701159143403, places=10)
        self.assertNotAlmostEqual(result["p"], p[1])

    def test_egger_rejects_degenerate_regressions(self):
        for g, se in (([1, 2], [1, 2]), ([2, 1, 3], [1, 1, 1]),
                      ([2, 1, 3], [1, 0, 2]), ([1, 1, 1], [1, .5, .25])):
            with self.subTest(g=g, se=se), self.assertRaises(ValueError):
                analysis.eggers_test(g, se)

    def test_offline_regeneration_in_isolated_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "meta-analysis"
            directory.mkdir()
            script = shutil.copyfile(SCRIPT, directory / SCRIPT.name)
            with redirect_stdout(StringIO()) as stream:
                runpy.run_path(str(script))
                self.assertEqual(stream.getvalue(), "")
                self.assertEqual(list(directory.iterdir()), [script])
                runpy.run_path(str(script), run_name="__main__")
            report = (directory / "results_summary.txt").read_text(encoding="utf-8")
            self.assertIn("t(6) = -4.280, p = 0.0052", report)
            self.assertIn("p < 0.0001", report)
            self.assertIn("Exploratory", report)
            self.assertNotIn("p = 0.0470", report)
            for filename in ("extracted_effect_sizes.csv", "leave_one_out.csv",
                             "leave_one_study_out.csv", "assumption_sensitivity.csv",
                             "tabibnia_omission_v1.csv", "estimator_intervals_v1.csv",
                             "study_influence_v1.csv", "source_sensitivity_v1.csv",
                             "results_summary.txt"):
                content = (directory / filename).read_bytes()
                self.assertNotIn(b"\r", content)
                self.assertEqual(content, (SCRIPT.parent / filename).read_bytes(), filename)
            for plot in ("forest_plot", "funnel_plot"):
                png = (root / "figures" / f"{plot}.png").read_bytes()
                pdf = (root / "figures" / f"{plot}.pdf").read_bytes()
                self.assertTrue(png.startswith(b"\x89PNG"))
                self.assertTrue(pdf.startswith(b"%PDF"))
                self.assertNotIn(b"/CreationDate", pdf)


if __name__ == "__main__":
    unittest.main()
