"""Cross-check the source audit against two earlier tables and the methods text."""

import csv
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "meta-analysis"
FLAGS = {"tabibnia2008": "Tabibnia", "niles2015": "Niles", "matejka2013": "Matejka"}
TABLE = "source_sensitivity_v1.csv"
INPUT = "extracted_effect_sizes.csv"
FITS = "estimator_intervals_v1.csv"
KEY = ("paired_r", "kircanski_contrast", "method")


def rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key(row):
    return tuple(row[col] for col in KEY)


class SourceAudit(unittest.TestCase):
    def test_nested_results_and_documented_counts(self):
        fits = {key(row): row for row in rows(FITS)
                if row["tabibnia"] == "included" and row["kircanski_contrast"] != "all_three"}
        influence = {(key(row), row["omitted_study_id"]): row
                     for row in rows("study_influence_v1.csv")}
        text = (ROOT / "docs/methodology-deep-dive.md").read_text(encoding="utf-8")
        data = rows(TABLE)
        self.assertEqual(len(fits), 36)
        self.assertEqual(len(data), 288)
        for statuses in product(("included", "omitted"), repeat=3):
            subset = [row for row in data if tuple(row[id_] for id_ in FLAGS) == statuses]
            self.assertEqual(len(subset), 36)
            self.assertEqual({key(row) for row in subset}, set(fits))
            dropped = [id_ for id_, status in zip(FLAGS, statuses) if status == "omitted"]
            label = " and ".join(FLAGS[id_] for id_ in dropped) or "None"
            if len(dropped) == 3:
                label = "All three"
            counts = [sum(float(row[p + "_lo"]) <= 0 <= float(row[p + "_hi"])
                          for row in subset) for p in ("ci", "hk", "mkh")]
            self.assertIn("| {} | {} | {} | {} | {} |".format(label, 6 - len(dropped), *counts), text)
            for row in subset:
                self.assertEqual(int(row["studies"]), 6 - len(dropped))
                self.assertEqual(row["studies"], row["contrasts"])
                if len(dropped) > 1:
                    continue
                other = influence[key(row), dropped[0]] if dropped else fits[key(row)]
                prefix = "without_" if dropped else ""
                for field in ("g", "tau2", "q", "ci_lo", "ci_hi", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi"):
                    self.assertAlmostEqual(float(row[field]), float(other[prefix + field]), delta=1e-10)

    def test_checker_handles_reordering_and_rejects_corruption(self):
        for mode in ("reversed", "missing", "duplicate", "label", "method", "flag", "number", "nonfinite"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                tables = {name: rows(name) for name in (TABLE, INPUT, FITS)}
                source = tables[TABLE]
                source.reverse()
                if mode == "missing":
                    source.pop()
                elif mode == "duplicate":
                    source[0] = source[1].copy()
                elif mode == "label":
                    source[0]["matejka2013"] = "removed"
                elif mode == "method":
                    source[0]["method"] = "other"
                elif mode == "flag":
                    next(r for r in tables[INPUT] if r["derivation"] == "unresolved")["derivation"] = "extracted"
                elif mode == "number":
                    source[0]["mkh_hi"] = "0"
                elif mode == "nonfinite":
                    source[0]["q"] = "nan"
                for name, records in tables.items():
                    with (Path(temp) / name).open("w", newline="", encoding="utf-8") as f:
                        writer = csv.DictWriter(f, fieldnames=list(records[0]))
                        writer.writeheader()
                        writer.writerows(records)
                result = subprocess.run([sys.executable, "-B", "-I", str(DATA / "check_intervals.py"),
                                         "--sources", temp], text=True, capture_output=True, timeout=30)
                if mode == "reversed":
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("288 source sensitivity fits", result.stdout)
                else:
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertIn("FAIL", result.stderr)
