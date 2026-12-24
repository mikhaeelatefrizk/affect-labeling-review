"""Offline, black-box tests for the independent interval checker."""

import csv
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest


DATA = Path(__file__).resolve().parents[1] / "meta-analysis"
CHECKER = DATA / "check_intervals.py"
EFFECTS = "extracted_effect_sizes.csv"
FITS = "estimator_intervals_v1.csv"
INFLUENCE = "study_influence_v1.csv"


class IntervalCheckTests(unittest.TestCase):
    def setUp(self):
        self.tables = {}
        for name in (EFFECTS, FITS):
            with (DATA / name).open(encoding="utf-8", newline="") as stream:
                self.tables[name] = list(csv.DictReader(stream))

    def check(self, folder, *, valid=False, influence=False):
        args = [sys.executable, "-I", "-B", str(CHECKER)]
        if influence:
            args.append("--influence")
        if folder is not None:
            for name, rows in self.tables.items():
                with (folder / name).open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                    writer.writeheader()
                    writer.writerows(rows)
            args.append(str(folder))
        result = subprocess.run(args, capture_output=True, text=True, timeout=30)
        if valid:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertRegex(result.stdout, r"\b96 fits,\s+744 numerical values\b")
            self.assertRegex(result.stdout, r"\bincluded:\s+0,\s*0,\s*0\b")
            self.assertRegex(result.stdout, r"\bomitted:\s+0,\s*20,\s*28\b")
            if influence:
                self.assertIn("216 whole-study comparisons", result.stdout)
                for study, counts in {
                    "kircanski2012": "0, 36, 36", "tabibnia2008": "0, 20, 28",
                    "niles2015": "0, 36, 36", "plaisted2022": "0, 0, 0",
                    "fitzpatrick2019": "0, 0, 0", "matejka2013": "0, 33, 36",
                }.items():
                    self.assertIn(f"{study}: {counts}\n", result.stdout)
        else:
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("FAIL", result.stderr)  # a handled error, not a crash

    def fixture(self, **options):
        with tempfile.TemporaryDirectory() as tmp:
            self.check(Path(tmp), **options)

    def test_original_and_shuffled_tables(self):
        self.check(None, valid=True)
        rng = random.Random(28)
        for rows in self.tables.values():
            rng.shuffle(rows)
        self.fixture(valid=True)

    def test_each_file_required(self):
        for name in (EFFECTS, FITS):
            with self.subTest(name=name):
                rows = self.tables.pop(name)
                self.fixture()
                self.tables[name] = rows

    def test_duplicate_or_missing_fit_key(self):
        rows = self.tables[FITS]
        rows.append(rows[0].copy())
        self.fixture()
        self.tables[FITS] = rows[1:-1]
        self.fixture()

    def test_bad_input_or_result(self):
        for name, field, value in (
            (EFFECTS, "study", "Unknown study"),
            (EFFECTS, "d", "NaN"),
            (EFFECTS, "n1", "0"),
            (FITS, "g", "NaN"),
            (FITS, "tau2", "1.2"),
            (FITS, "ci_lo", ""),
        ):
            with self.subTest(file=name, field=field):
                row = self.tables[name][0]
                original, row[field] = row[field], value
                self.fixture()
                row[field] = original

    def test_omission_requires_its_own_fit_and_counts(self):
        pair = {r["tabibnia"]: r for r in self.tables[FITS]
                if float(r["paired_r"]) == 0.5 and r["method"] == "DL"
                and "exposure-only" in r["kircanski_contrast"]}
        for field in ("g", "studies", "contrasts", "hk_hi", "mkh_hi"):
            with self.subTest(field=field):
                row = pair["omitted"]
                original, row[field] = row[field], pair["included"][field]
                self.fixture()
                row[field] = original

    def test_shared_comparisons_exclude_small_sample_intervals(self):
        shared = [r for r in self.tables[FITS] if r["kircanski_contrast"] == "all_three"]
        self.assertEqual(len(shared), 24)
        for field in ("q", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi"):
            with self.subTest(field=field):
                self.assertTrue(all(row[field] == "" for row in shared))
                shared[0][field] = "0"
                self.fixture()
                shared[0][field] = ""

    def test_whole_study_pairs_match_saved_grid_and_survive_reordering(self):
        with (DATA / INFLUENCE).open(encoding="utf-8", newline="") as stream:
            pairs = self.tables[INFLUENCE] = list(csv.DictReader(stream))
        self.assertEqual(len(pairs), 216)
        keys = ("paired_r", "kircanski_contrast", "method")
        previous = {tuple(row[k] for k in keys) + (row["tabibnia"],): row
                    for row in self.tables[FITS]}
        without_kircanski = {}
        for row in pairs:
            key = tuple(row[k] for k in keys)
            self.assertNotEqual(key[1], "all_three")
            for side, tag in (("full_", "included"), ("without_", "omitted")):
                if tag == "omitted" and row["omitted_study_id"] != "tabibnia2008":
                    continue
                prior = previous[key + (tag,)]
                for field, value in row.items():
                    if field.startswith(side):
                        self.assertAlmostEqual(float(value), float(prior[field[len(side):]]), delta=1e-11)
            if row["omitted_study_id"] == "kircanski2012":
                # All three choices leave precisely the same five studies.
                without = tuple(v for k, v in row.items() if k.startswith("without_"))
                without_kircanski.setdefault((key[0], key[2]), []).append(without)
        self.assertEqual(len(without_kircanski), 12)
        for copies in without_kircanski.values():
            self.assertEqual(len(copies), 3)
            self.assertEqual(len(set(copies)), 1)
        rng = random.Random(30)
        for rows in self.tables.values():
            rng.shuffle(rows)
        self.fixture(valid=True, influence=True)

    def test_bad_omissions_fail_even_when_original_grid_is_valid(self):
        self.fixture(influence=True)  # Missing the third CSV.
        with (DATA / INFLUENCE).open(encoding="utf-8", newline="") as stream:
            pairs = self.tables[INFLUENCE] = list(csv.DictReader(stream))
        row = next(r for r in pairs if r["omitted_study_id"] == "matejka2013"
                   and r["paired_r"] == "0.5" and "exposure-only" in r["kircanski_contrast"]
                   and r["method"] == "DL")
        # A nearly unchanged mean can hide a material change in uncertainty.
        self.assertLess(abs(float(row["delta_g"])), 0.002)
        self.assertLess(float(row["full_mkh_hi"]), 0)
        self.assertGreater(float(row["without_mkh_hi"]), 0)
        for field, wrong in (
            ("full_studies", "5"), ("without_contrasts", "6"),
            ("without_q", row["full_q"]), ("without_mkh_hi", row["full_mkh_hi"]),
            ("delta_g", str(-float(row["delta_g"]))), ("full_g", "NaN"),
            ("kircanski_contrast", "all_three"),
        ):
            with self.subTest(field=field):
                value, row[field] = row[field], wrong
                self.fixture(influence=True)
                row[field] = value
        # Swap two deletion labels without changing key coverage or counts.
        other = next(r for r in pairs if r["omitted_study_id"] == "fitzpatrick2019"
                     and all(r[k] == row[k] for k in ("paired_r", "kircanski_contrast", "method")))
        key = "omitted_study_id"
        row[key], other[key] = other[key], row[key]
        self.fixture(influence=True)
        row[key], other[key] = other[key], row[key]
        pairs.append(row.copy())
        self.fixture(influence=True)
        self.tables[INFLUENCE] = pairs[1:-1]
        self.fixture(influence=True)


if __name__ == "__main__":
    unittest.main()
