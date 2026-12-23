"""Independent coverage checks for the pooled contrast crosswalk."""

from __future__ import annotations

import csv
import math
import runpy
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import build_contrast_sources as trace
from scripts import reproduce

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "meta-analysis/contrast_sources.csv"
WEIGHTS = "meta-analysis/study_weights_v1.csv"


def records(name: str) -> list[dict[str, str]]:
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


class ContrastSourceTests(unittest.TestCase):
    def test_all_and_only_pooled_contrasts_are_traceable(self) -> None:
        linked = trace.sources(ROOT)
        self.assertEqual(linked, records(OUTPUT))
        effects = records("meta-analysis/extracted_effect_sizes.csv")
        omitted = records("meta-analysis/leave_one_study_out.csv")
        self.assertEqual(
            Counter(r["study"] for r in linked), Counter(r["study"] for r in effects)
        )
        counts = Counter(r["study_id"] for r in linked)
        self.assertEqual(
            counts, {r["omitted"]: int(r["contrasts_removed"]) for r in omitted}
        )
        papers = {
            r["bibtex_key"]: r for r in records("data/screening/included_papers.csv")
        }
        self.assertIn("mcrae2010", papers)
        self.assertNotIn("mcrae2010", counts)
        self.assertEqual((len(linked), len(counts), counts["kircanski2012"]), (8, 6, 3))
        for row in linked:
            key = row["study_id"]
            self.assertEqual(int(row["contrasts_in_study"]), counts[key])
            for field in ("title", "doi", "year"):
                self.assertEqual(row[field], papers[key][field])

    def test_snapshot_links_and_pending_ratings_are_explicit(self) -> None:
        # Audit the actual shipped rows against the retained snapshot and ratings.
        by_id = {r["study_id"]: r for r in records(OUTPUT)}
        expected = {
            "kircanski2012": ("22902568", "doi_exact", "Some concerns"),
            "tabibnia2008": ("", "unmatched", "Some concerns"),
            "niles2015": ("25795524", "doi_exact", "Some concerns"),
            "plaisted2022": ("34847497", "doi_exact", "Low"),
            "fitzpatrick2019": ("31374483", "doi_exact", "Not assessed"),
            "matejka2013": ("23675363", "title_jaccard_1.00", "Not assessed"),
        }
        self.assertEqual(set(by_id), set(expected))
        self.assertEqual(by_id["matejka2013"]["doi"], "")
        for key, row in by_id.items():
            self.assertEqual(row["snapshot_date"], "2026-05-10")
            self.assertEqual(
                (row["snapshot_pmid"], row["snapshot_match"], row["bias_overall"]),
                expected[key],
            )

    def test_invalid_joins_fail_before_publication(self) -> None:
        paper = {"subset": "psychophysiology_meta_analysis", "year": "2026"}
        contrast = {"study_id": "demo", "study": "Demo 2026", "year": 2026}
        rating = {"study": "Demo (2026)", "overall": "Low"}
        cases = [
            ([contrast], {}, [rating], "publication"),
            ([contrast], {"demo": dict(paper, year="2025")}, [rating], "publication"),
            (
                [contrast],
                {"demo": dict(paper, subset="other")},
                [rating],
                "publication",
            ),
            ([contrast], {"demo": paper}, [], "Missing risk"),
            ([contrast], {"demo": paper}, [rating, rating], "Duplicate study"),
            ([contrast, contrast], {"demo": paper}, [rating], "duplicate contrasts"),
            ([dict(contrast, study_id="unknown")], {}, [], "mapping"),
        ]
        with patch.object(trace, "BIAS_LABELS", {"demo": "Demo (2026)"}):
            for entries, papers, ratings, expected in cases:
                with (
                    self.subTest(expected=expected),
                    self.assertRaisesRegex(ValueError, expected),
                ):
                    trace.link_contrasts(entries, papers, ratings, {}, "2026-01-01")

    def test_stale_crosswalk_or_weights_fail_isolated_verification(self) -> None:
        self.assertIn("scripts/build_contrast_sources.py", reproduce.STEPS)
        with tempfile.TemporaryDirectory() as name:
            dirty = Path(name)
            for table in reproduce.TABLES:
                (dirty / table).parent.mkdir(exist_ok=True, parents=True)
                (dirty / table).write_bytes((ROOT / table).read_bytes())
            for table in (OUTPUT, WEIGHTS):
                with self.subTest(table=table):
                    self.assertIn(table, reproduce.TABLES)
                    (dirty / table).write_bytes(b"stale")
                    with self.assertRaisesRegex(ValueError, table):
                        reproduce.verify(dirty, ROOT)
                    self.assertEqual((dirty / table).read_bytes(), b"stale")
                    (dirty / table).write_bytes((ROOT / table).read_bytes())


class StudyWeightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = runpy.run_path(str(ROOT / "meta-analysis/run_meta_analysis.py"))
        cls.links = records(OUTPUT)
        cls.audit = records(WEIGHTS)

    def test_saved_weights_reconstruct_each_fit_from_verbatim_effect_rows(self):
        # Derive tau² and weights independently of the generator and its model code.
        links = {row["study"]: row for row in self.links}
        effects = records("meta-analysis/extracted_effect_sizes.csv")
        by_fit = {
            "primary": effects,
            "UCLA": [r for r in effects if r["lab"] == "UCLA"],
            "other_labs": [r for r in effects if r["lab"] != "UCLA"],
        }
        self.assertEqual(
            Counter(r["fit"] for r in self.audit),
            {"primary": 6, "UCLA": 3, "other_labs": 3},
        )
        for fit, rows in by_fit.items():
            fixed = [1 / float(r["var_g"]) for r in rows]
            g = [float(r["g"]) for r in rows]
            mean = sum(w * x for w, x in zip(fixed, g)) / sum(fixed)
            q = sum(w * (x - mean) ** 2 for w, x in zip(fixed, g))
            c = sum(fixed) - sum(w * w for w in fixed) / sum(fixed)
            tau2 = max(0, (q - len(rows) + 1) / c)
            weights = [1 / (float(r["var_g"]) + tau2) for r in rows]
            ids = [links[r["study"]]["study_id"] for r in rows]
            saved = {r["study_id"]: r for r in self.audit if r["fit"] == fit}
            self.assertEqual(set(saved), set(ids))
            self.assertNotIn("mcrae2010", saved)
            for key, row in saved.items():
                group = [i for i, study_id in enumerate(ids) if key == study_id]
                weight = sum(weights[i] for i in group)
                subtotal = sum(weights[i] * g[i] for i in group)
                self.assertEqual(int(row["contrasts_in_study"]), len(group))
                for i in group:
                    source = links[rows[i]["study"]]
                    self.assertEqual(row["bias_overall"], source["bias_overall"])
                    self.assertEqual(row["snapshot_match"], source["snapshot_match"])
                self.assertAlmostEqual(float(row["tau2"]), tau2, places=12)
                self.assertAlmostEqual(float(row["random_weight"]), weight, places=9)
                self.assertAlmostEqual(
                    float(row["weight_percent"]), 100 * weight / sum(weights), places=9
                )
                self.assertAlmostEqual(
                    float(row["g_contribution"]), subtotal / sum(weights), places=11
                )
            self.assertAlmostEqual(
                sum(float(r["weight_percent"]) for r in saved.values()), 100
            )
            pooled = sum(float(r["g_contribution"]) for r in saved.values())
            self.assertAlmostEqual(
                pooled, sum(w * x for w, x in zip(weights, g)) / sum(weights), places=11
            )
            self.assertEqual(
                f"{pooled:.3f}",
                {"primary": "-0.493", "UCLA": "-0.745", "other_labs": "-0.227"}[fit],
            )
            unassessed = sum(
                float(r["weight_percent"])
                for r in saved.values()
                if r["bias_overall"] == "Not assessed"
            )
            self.assertEqual(
                round(unassessed, 1),
                {"primary": 36.7, "UCLA": 0, "other_labs": 76.9}[fit],
            )

    def test_reordered_source_links_and_invalid_joins(self):
        self.assertEqual(trace.study_weights(self.model, self.links[::-1]), self.audit)
        first = next(r for r in self.links if r["study_id"] == "kircanski2012")
        other = [r for r in self.links if r is not first]
        for invalid in (
            other,
            self.links + [first],
            [dict(first, study_id="mcrae2010"), *other],
            [dict(first, year="1999"), *other],
            [dict(first, bias_overall=""), *other],
            [dict(first, contrasts_in_study="1"), *other],
            [dict(first, bias_overall="Low"), *other],
            [dict(first, snapshot_match="unmatched"), *other],
        ):
            with self.subTest(first=invalid[0]["study"]), self.assertRaises(ValueError):
                trace.study_weights(self.model, invalid)
        # Also reject a silent exclusion on both sides of an otherwise matching join.
        without = [r for r in self.model["studies"] if r["study_id"] != "matejka2013"]
        matching = [r for r in self.links if r["study_id"] != "matejka2013"]
        with self.assertRaisesRegex(ValueError, "coverage"):
            trace.study_weights(dict(self.model, studies=without), matching)

    def test_invalid_fit_cannot_be_published(self):
        def invalid_variance(rows):
            effects = self.model["effect_sizes"](rows)
            effects.loc[0, "var_g"] = 0
            return effects

        with self.assertRaisesRegex(ValueError, "variances"):
            trace.study_weights(
                dict(self.model, effect_sizes=invalid_variance), self.links
            )

        for bad in ({"tau2": math.nan}, {"tau2": -1.0}, {"g": 0.0}):

            def faulty(*args):
                return {**self.model["random_effects"](*args), **bad}

            with self.subTest(bad=bad), self.assertRaises(ValueError):
                trace.study_weights(dict(self.model, random_effects=faulty), self.links)
