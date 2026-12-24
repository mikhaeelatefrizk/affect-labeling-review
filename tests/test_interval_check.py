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


class IntervalCheckTests(unittest.TestCase):
    def setUp(self):
        self.tables = {}
        for name in (EFFECTS, FITS):
            with (DATA / name).open(encoding="utf-8", newline="") as stream:
                self.tables[name] = list(csv.DictReader(stream))

    def check(self, folder, *, valid=False):
        args = [sys.executable, "-I", "-B", str(CHECKER)]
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


if __name__ == "__main__":
    unittest.main()
