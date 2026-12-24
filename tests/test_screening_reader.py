"""Exercise the offline reader's actual JSON parser against fictional CLI reports."""

import base64
from copy import deepcopy
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
# Universal newline translation matches the HTML parser on Windows and Linux.
HTML = (SCRIPTS / "screening-reader.html").read_text(encoding="utf-8")
SCRIPT, = re.findall(r"<script>(.*?)</script>", HTML, re.DOTALL)


class ReaderIntegrity(unittest.TestCase):
    def test_browser_script_digest(self):
        digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
        policy, = re.findall(r'http-equiv="Content-Security-Policy" content="([^"]+)"', HTML)
        self.assertIn("default-src 'none'", policy.split("; "))
        self.assertIn(f"script-src 'sha256-{digest}'", policy.split("; "))


def candidate(key):
    return {"record_id": key, "title": "Transit study / رحلة الحافلة " + key[-8:]}


def vote(key, reader, decision, stage="title_abstract", **fields):
    row = dict(candidate(key), screener_id=reader, decision_stage=stage, decision=decision,
               screening_date="2024-02-29", notes="Fictional explanation " + reader)
    if decision == "include":
        row["synthesis_subset"] = "behavioral_self_report"
    else:
        row["exclusion_reason"] = "other"
    return row | fields


def report(ids, a, b, stage="title_abstract", *, complete=True):
    with tempfile.TemporaryDirectory() as folder:
        for name, rows in [("corpus", list(map(candidate, ids))), ("a", a), ("b", b[::-1])]:
            with (Path(folder) / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, sorted(set().union(*(row.keys() for row in rows))))
                writer.writeheader()
                writer.writerows(rows)
        run = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(SCRIPTS / "compare_screening.py"),
             "--corpus", "corpus.csv", "--stage", stage, "a.csv", "b.csv", "--output", "result.json"],
            cwd=folder, capture_output=True, timeout=30,
        )
        if run.returncode != (0 if complete else 1):
            raise AssertionError(run.stderr.decode())
        return json.loads((Path(folder) / "result.json").read_bytes())


class ScreeningReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which("node")
        if not cls.node:
            if os.environ.get("GITHUB_ACTIONS"):
                raise AssertionError("Node.js is required to test the screening reader on GitHub Actions")
            raise unittest.SkipTest("Install Node.js to run the offline reader's JavaScript checks")

        def first(key, decision="include", **options):
            return vote(key, "A", decision, **options)

        def second(key, decision="exclude", **options):
            return vote(key, "B", decision, **options)

        ids = ["s1", "s2", "s3", "s4", "s5"]
        doi = "10.9999/training-only"
        a = [first("s1", doi=doi), first("s2", "exclude", doi=doi), first("s3"),
             first("s4", "exclude", exclusion_reason="wrong_design"), first("s5")]
        b = [second("s1"), second("s2"), second("s3", "include", synthesis_subset="prior_meta_analyses"),
             second("s4", exclusion_reason="off_topic"), second("s5")]
        full = "full_text"
        long_id = "route:" + "a" * 512
        cls.examples = {
            "overlap": report(ids, a, b),
            "reversed": report(ids, b, a),
            "missing": report(
                ["x1", "x2", "x3"], [first("x1", stage=full), first("x9", doi=doi)],
                [second("x2"), second("x9", doi=doi), second("x8", doi=doi.upper())], complete=False),
            "conflicts": report(
                ["f1", "f2", "f3"],
                [first("f1", stage=full, pmid="881"), first("f2", stage=full),
                 first("f3", stage=full, year=2024, abstract="Garden tram")],
                [second("f1", stage=full), second("f2", stage=full, pmid="881"),
                 second("f3", stage="combined", year=2023, abstract="Revised")], full, complete=False),
            "unflagged": report(["f"], [first("f", stage=full)], [second("f", "include", stage=full)], full),
            "combined": report(["c"], [first("c", stage="combined")], [second("c", stage="combined")], "combined"),
            # An outside ID can be the second owner of a reassigned PMID.
            "outside": report(["target"], [first("target", pmid="41041")],
                              [second("outside", pmid="41041")], complete=False),
            "long_id_with_colon": report([long_id], [first(long_id)], [second(long_id)]),
        }

    def check_inputs(self, inputs, *, accepted):
        # Use the original script up to the DOM interaction code. Feed raw JSON
        # strings on stdin so duplicate keys survive and Windows command limits
        # do not constrain the size of the embedded examples or fixtures.
        definitions, marker, _ = SCRIPT.partition("\nfunction show(")
        self.assertTrue(marker)
        harness = definitions + "\nconst inputs = " + json.dumps(list(inputs.values())) + ";\n" + """
        for (const sample of Object.values(samples)) readReport(JSON.stringify(sample));
        const outcomes = inputs.map(text => {
            try { readReport(text); return true }
            catch { return false }
        });
        process.stdout.write(JSON.stringify(outcomes));
        """
        proc = subprocess.run([self.node, "-"], input=harness.encode(), capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        for name, outcome in zip(inputs, json.loads(proc.stdout), strict=True):
            with self.subTest(case=name):
                self.assertIs(outcome, accepted)

    def test_real_reports_and_overlapping_flags(self):
        e = self.examples
        self.assertEqual(e["missing"]["coverage"]["comparable"], 0)
        self.assertEqual(e["missing"]["coverage"]["outside_corpus"], 2)
        self.assertEqual(e["overlap"]["flag_counts"], {
            "shared_doi": 2, "different_other_notes": 1, "different_subsets": 1,
            "different_reasons": 1, "different_decisions": 2,
        })
        self.assertEqual(e["reversed"]["decisions_a_by_b"]["exclude"]["include"], 2)
        self.assertEqual(e["outside"]["flag_counts"]["reassigned_pmid"], 1)
        self.assertFalse(e["unflagged"]["review"])
        self.check_inputs({name: json.dumps(d) for name, d in e.items()}, accepted=True)

    def test_inconsistent_counts_votes_and_provenance(self):
        cases = {}

        def changed(name, source="overlap"):
            cases[name] = deepcopy(self.examples[source])
            return cases[name]

        changed("diagonal")["same_decision"] += 1
        changed("rows", "missing")["coverage"]["rows_b"] += 1
        changed("extras", "missing")["coverage"]["outside_corpus"] -= 1
        changed("denominator")["coverage"]["candidates"] += 1
        changed("negative")["coverage"]["rows_a"] = -1
        changed("completion", "missing")["complete_coverage"] = True
        changed("fraction")["decisions_a_by_b"]["include"]["exclude"] = 1.1
        changed("stage", "combined")["review"][0]["a"]["decision_stage"] = "full_text"
        changed("tally")["flag_counts"]["shared_doi"] -= 1
        changed("duplicate ID")["review"][1]["record_id"] = "s1"
        changed("omitted vote", "combined")["review"].clear()
        changed("unexpected free text")["review"][0]["a"]["notes"] = "Not in the report format"
        matrix = changed("transposed matrix")["decisions_a_by_b"]
        matrix["include"]["exclude"], matrix["exclude"]["include"] = 0, 2
        row = changed("swapped votes")["review"][0]
        row["a"], row["b"] = row["b"], row["a"]
        for key in ("b", "corpus"):
            hashes = changed("identical inputs " + key)["sha256"]
            hashes[key] = hashes["a"]
        single = changed("singleton DOI")
        single["review"][0]["flags"].remove("shared_doi")
        single["flag_counts"]["shared_doi"] -= 1
        missing = changed("conflict with no votes", "missing")
        next(r for r in missing["review"] if r["record_id"] == "x3")["flags"].append("conflicting_title")
        missing["flag_counts"]["conflicting_title"] = 1
        pmid = changed("singleton PMID", "conflicts")
        pmid["review"][0]["flags"] = ["conflicting_pmid"]
        pmid["flag_counts"].update(conflicting_pmid=1, reassigned_pmid=1)
        self.check_inputs({name: json.dumps(d) for name, d in cases.items()}, accepted=False)

    def test_duplicate_keys_before_valid_values(self):
        original = self.examples["overlap"]
        raw = json.dumps(original)
        duplicates = {
            "top level": '{"stage":"combined",' + raw[1:],
            "nested": raw.replace('"rows_a":', '"rows_a":0,"rows_a":', 1),
            "escaped": raw.replace('"decision":', r'"\u0064ecision":"exclude","decision":', 1),
        }
        for text in duplicates.values():
            self.assertNotEqual(text, raw)
            self.assertEqual(json.loads(text), original)  # A last-key-wins parser misses each defect.
        self.check_inputs(duplicates, accepted=False)

    def test_malformed_reports(self):
        raw = json.dumps(self.examples["combined"])
        self.check_inputs({"empty": "", "truncated": raw[:-1], "multiple": raw + raw,
                           "wrong root": "[]", "null": "null", "missing keys": "{}"}, accepted=False)


if __name__ == "__main__":
    unittest.main()
