"""Offline regression tests for two new screening passes. All decisions are fictional."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import compare_screening as tool


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        stream.write("# Fictional transit study, with a leading provenance line\n")
        writer = csv.DictWriter(stream, fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        writer.writeheader()
        writer.writerows(rows)
    return path


class CompareScreening(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = "title_abstract"
        self.candidates = [
            {"record_id": f"entry-{n}", "title": f'مواعيد النقل, "route {n}"\nPart B'}
            for n in range(6)
        ]
        self.corpus = write(self.root / "source.csv", self.candidates)
        self.path_a = self.root / "private-A.csv"
        self.path_b = self.root / "private-B.csv"
        self.report = self.root / "report.json"
        self.a = self.decisions("reader-A", "IIEEIE")
        self.b = self.decisions("reader-B", "IIEEEI")

    def decisions(self, code, choices):
        rows = []
        for source, decision in zip(self.candidates, choices):
            row = dict(source, decision_stage=self.stage, screener_id=code,
                       screening_date="2024-02-29", notes="private free text")
            if decision == "I":
                row.update(decision="include", synthesis_subset="behavioral_self_report")
            else:
                row.update(decision="exclude", exclusion_reason="off_topic")
            rows.append(row)
        return rows

    def prepare(self):
        write(self.path_a, self.a)
        write(self.path_b, self.b[::-1])

    def compare(self):
        self.prepare()
        return tool.compare(self.corpus, self.path_a, self.path_b, self.stage)

    def run_cli(self, expected, *options):
        run = subprocess.run(
            [sys.executable, "-I", "-B", "-S", tool.__file__, "--stage", self.stage,
             "--corpus", self.corpus, self.path_a, self.path_b, *options],
            cwd=self.root, capture_output=True, timeout=30,
        )
        self.assertEqual(run.returncode, expected, run.stderr)
        text = (run.stdout + run.stderr).decode("utf-8")
        for secret in ("private", "entry-0", "reader-A", "reader-B", "route 0"):
            self.assertNotIn(secret, text)
        return text

    def test_portable_script_matches_repository_vocabulary(self):
        schema = Path(tool.__file__).resolve().parents[1] / "data/screening/screening_log.schema.json"
        fields = json.loads(schema.read_text(encoding="utf-8"))["properties"]
        self.assertEqual(set(fields), tool.CITATION | tool.DECISIONS | tool.OPTIONAL)
        for name, choices in [("exclusion_reason", tool.REASONS), ("synthesis_subset", tool.SUBSETS),
                              ("decision_stage", tool.STAGES), ("source_database", tool.DATABASES)]:
            self.assertEqual(set(fields[name]["enum"]) - {None}, set(choices))

    def test_all_four_cells_codes_and_private_notes(self):
        self.b[1]["synthesis_subset"] = "prior_meta_analyses"
        self.a[2]["exclusion_reason"] = self.b[2]["exclusion_reason"] = "other"
        self.b[2]["notes"] = "additional private explanation"
        self.b[3]["exclusion_reason"] = "wrong_design"
        self.prepare()
        originals = {p: p.read_bytes() for p in (self.corpus, self.path_a, self.path_b)}
        text = self.run_cli(0, "--output", self.report)
        self.assertIn("Same decision: 4 of 6", text)
        result = json.loads(self.report.read_bytes())
        self.assertEqual(result["sha256"], {name: hashlib.sha256(raw).hexdigest()
                                            for name, raw in zip(("corpus", "a", "b"), originals.values())})
        self.assertEqual(result["decisions_a_by_b"], {"include": {"include": 2, "exclude": 1},
                                                    "exclude": {"include": 1, "exclude": 2}})
        self.assertEqual(result["flag_counts"], {"different_decisions": 2, "different_subsets": 1,
                                                "different_reasons": 1, "different_other_notes": 1})
        self.assertTrue(result["complete_coverage"])
        saved = self.report.read_bytes()
        for value in ("reader-A", "reader-B", "route 0", "private", "2024-02-29"):
            self.assertNotIn(value, saved.decode())
        self.assertIn("already exists", self.run_cli(2, "--output", self.report))
        self.run_cli(2, "--output", self.corpus)
        self.assertEqual(self.report.read_bytes(), saved)
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)

    def test_partial_pairing_never_counts_unpaired_decisions_as_disagreements(self):
        self.a = self.a[:4]
        self.b = self.b[1:5] + [dict(self.b[0], record_id="extra")]
        self.b[0]["decision_stage"] = "full_text"
        self.b[1]["title"] += " changed"
        self.prepare()
        self.run_cli(1, "--output", self.report)
        result = json.loads(self.report.read_bytes())
        self.assertEqual(result["coverage"], {"candidates": 6, "rows_a": 4, "rows_b": 5, "comparable": 1,
                                             "outside_corpus": 1, "not_comparable": 5})
        self.assertFalse(result["complete_coverage"])
        self.assertEqual(result["same_decision"], 1)
        self.assertEqual(result["flag_counts"], {"missing_a": 2, "missing_b": 2, "outside_corpus": 1,
                                                "wrong_stage_b": 1, "conflicting_title": 1})
        self.assertEqual(len(result["review"]), 6)
        self.stage = "combined"
        self.assertIn("No comparable decisions", self.run_cli(1))

    def test_cross_log_conflicts_without_identifiers_in_candidates(self):
        self.a[0]["doi"] = "10.1234/route-a"
        self.b[0]["doi"] = "10.1234/route-b"
        self.a[1]["pmid"] = self.b[2]["pmid"] = "100"
        self.a[3]["year"], self.b[3]["year"] = "2010", "2011"
        self.a[4]["abstract"], self.b[4]["abstract"] = "First", "Revised"
        self.a[5]["doi"], self.b[5]["doi"] = "10.1234/FOO", "10.1234/foo"
        result = self.compare()
        self.assertEqual(result["coverage"]["comparable"], 1)
        self.assertEqual(result["flag_counts"], {"conflicting_doi": 1, "reassigned_pmid": 2,
                                                "conflicting_year": 1, "conflicting_abstract": 1,
                                                "different_decisions": 1})
        self.assertEqual(result["decisions_a_by_b"]["exclude"]["include"], 1)
        self.assertEqual(result["decisions_a_by_b"]["include"]["exclude"], 0)

    def test_shared_doi_is_a_record_level_warning_never_an_automatic_merge(self):
        for n in (0, 1):
            self.candidates[n].update(doi="10.1234/shared", pmid=str(100 + n))
        write(self.corpus, self.candidates)
        result = self.compare()
        self.assertEqual(result["coverage"]["comparable"], 6)
        self.assertEqual(result["flag_counts"]["shared_doi"], 2)
        self.assertEqual([x["record_id"] for x in result["review"] if "shared_doi" in x["flags"]],
                         ["entry-0", "entry-1"])

    def test_visible_reviewer_codes_and_invisible_aliases(self):
        for row in self.a:
            row["screener_id"] = "مراجع أ"
        for index, row in enumerate(self.b):
            row["screener_id"] = "مراجع ب" + ("\u200f" if index % 2 else "")
        self.prepare()
        original = self.path_b.read_bytes()
        self.run_cli(0, "--output", self.report)
        self.assertEqual(original, self.path_b.read_bytes())
        self.assertNotIn("مراجع", str(json.loads(self.report.read_bytes())))
        self.report.unlink()
        for alias in ("مراجع أ\u200f", "مر\u200bاجع أ", "مراجع ا\u200f\u0654",
                      "مراجع أ\ufe0f", "مراجع أ\U000e0100"):
            with self.subTest(alias=alias):
                for row in self.b:
                    row["screener_id"] = alias
                with self.assertRaisesRegex(tool.Invalid, "distinct reviewer codes"):
                    self.compare()
        self.prepare()
        error = self.run_cli(2, "--output", self.report)
        self.assertNotIn("مراجع", error)
        self.assertFalse(self.report.exists())
        # Real accents, marks and letters from other scripts still distinguish codes.
        for code in ("مُراجع أ", "مراجع إ", "réviseur", "पाठक", "審査員", "خواننده‌ دوم"):
            with self.subTest(code=code):
                self.assertTrue(tool.human_reviewer_key(code))
                self.assertNotEqual(tool.human_reviewer_key(code), tool.human_reviewer_key("مراجع أ"))

    def test_nonprinting_required_values_cannot_count_as_review(self):
        for code in ("\u200f", "\u200b\u200d\ufeff", "\x00", "\u2800", "\u0301", "\u3164",
                     "\u034f\ufe0f", "\u200eＭＡＮＵＳＣＲＩＰＴ_extract_2026",
                     "derived_\u2066pubmed_2026\u2069"):
            with self.subTest(code=code):
                for row in self.b:
                    row["screener_id"] = code
                with self.assertRaisesRegex(tool.Invalid, "visible human reviewer"):
                    self.compare()
        self.b = self.decisions("reader-B", "IIEEEI")
        for changes in ({"title": "\u200f"}, {"doi": "10.1234/\u200f"}, {"doi": "10.1234/transit\u200b"},
                        {"record_id": "entry-2\u200b"}, {"pmid": "220\u200f"},
                        {"exclusion_reason": "other", "notes": "\u200f\u200e"}):
            with self.subTest(changes=changes):
                self.b[2] = dict(self.a[2], screener_id="reader-B", **changes)
                with self.assertRaises(tool.Invalid):
                    self.compare()
        self.b[2].update(notes="اتُّخذ القرار في المحطة\u200f", doi="10.1234/قطار")
        self.assertTrue(self.compare()["complete_coverage"])

    def test_malformed_or_ambiguous_reviews_do_not_produce_a_report(self):
        for bad in ({"decision": "maybe"}, {"synthesis_subset": ""}, {"screener_id": " "},
                    {"decision_stage": "arbitrary"}, {"pmid": "001"}, {"doi": "bad"},
                    {"screening_date": "2025-02-29"}, {"screener_id": "derived_pubmed_2026"},
                    {"screener_id": "manuscript_extract_2026"}, {"exclusion_reason": "off_topic"},
                    {"screener_id": "mixed"}, {"record_id": "entry-1"}):
            with self.subTest(change=bad):
                self.b[0] = dict(self.a[0], screener_id="reader-B")
                self.b[0].update(bad)
                with self.assertRaises(tool.Invalid):
                    self.compare()
        for row in self.b:
            row["screener_id"] = " ＲＥＡＤＥＲ-a "
        self.b[0]["record_id"] = "entry-0"
        self.prepare()
        self.assertIn("distinct reviewer codes", self.run_cli(2, "--output", self.report))
        self.assertFalse(self.report.exists())
        self.path_b.write_bytes(self.path_a.read_bytes())
        self.assertIn("distinct reviewer codes", self.run_cli(2))
        for text in ("record_id,title\nx,y\n", "record_id,record_id,title\na,b,c\n", '"bad'):
            self.path_b.write_text(text, encoding="utf-8")
            self.run_cli(2, "--output", self.report)
            self.assertFalse(self.report.exists())


if __name__ == "__main__":
    unittest.main()
