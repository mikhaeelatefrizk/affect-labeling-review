"""Offline discrepancy export tests using fictional bilingual transit records."""

import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import compare_screening as comparator
from scripts import screening_worksheet as worksheet


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, sorted(set().union(*(row.keys() for row in rows))))
        writer.writeheader()
        writer.writerows(rows)


def read_sheet(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class ScreeningWorksheet(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.corpus = self.root / "records.csv"
        self.a, self.b = self.root / "private-a.csv", self.root / "private-b.csv"
        self.report = self.root / "comparison.json"
        self.output = self.root / "cases.csv"
        self.inputs = [self.corpus, self.a, self.b]
        self.stage = "title_abstract"
        keys = ["-1-2", "0031", "3E7", "2024-02-03", "no:A", "no:B", "neither",
                "stage", "citation", "agreed", "doi1", "doi2"]
        self.refs = [{"record_id": key, "title": f'=Transit, "محطة القطار"\n{key}'} for key in keys]
        self.left, self.right = [], []
        for reader, log in [("أ", self.left), ("ب", self.right)]:
            for ref in self.refs:
                key = ref["record_id"]
                if key == "neither" or key == ("no:A" if reader == "أ" else "no:B"):
                    continue
                row = dict(ref, screener_id="قارئ " + reader, screening_date="2024-02-29",
                           decision_stage=self.stage, notes="@private-" + reader)
                if key == "-1-2" and reader == "ب":
                    row.update(decision="exclude", exclusion_reason="off_topic")
                elif key == "3E7":
                    row.update(decision="exclude", exclusion_reason="other")
                elif key == "2024-02-03":
                    row.update(decision="exclude", exclusion_reason="wrong_design" if reader == "أ" else "off_topic")
                else:
                    row.update(decision="include", synthesis_subset="behavioral_self_report")
                if key in ("-1-2", "0031"):
                    row.update(doi="10.9999/double")
                if key in ("doi1", "doi2"):
                    row.update(doi="10.9999/warning")
                if reader == "ب":
                    if key == "0031":
                        row.update(synthesis_subset="prior_meta_analyses")
                    elif key == "stage":
                        row.update(decision_stage="full_text")
                    elif key == "citation":
                        row.update(title="+Different source")
                log.append(row)
        self.right.append(dict(self.right[0], record_id="extra", doi=""))
        write_csv(self.corpus, self.refs)
        write_csv(self.a, self.left)
        write_csv(self.b, self.right[::-1])

    def cli(self, script, status, *args):
        process = subprocess.run(
            [sys.executable, "-I", "-B", "-S", script, "--corpus", self.corpus, "--stage", self.stage,
             self.a, self.b, *args], cwd=self.root, capture_output=True, timeout=30,
        )
        self.assertEqual(process.returncode, status, process.stderr)
        messages = (process.stdout + process.stderr).decode()
        for private in ("private", "Transit", "قارئ", "no:A", "0031"):
            self.assertNotIn(private, messages)
        return messages

    def export(self):
        return worksheet.export(*self.inputs, self.stage, self.report, self.output)

    def test_cli_preserves_every_flagged_case_and_leaves_adjudication_blank(self):
        self.cli(comparator.__file__, 1, "--output", self.report)
        original = {f: f.read_bytes() for f in [*self.inputs, self.report]}
        result = self.cli(worksheet.__file__, 1, "--report", self.report, "--output", self.output)
        self.assertIn("No decisions resolved", result)
        report = json.loads(original[self.report])
        rows = read_sheet(self.output)
        indexed = {row["record_key"]: row for row in rows}
        self.assertEqual(len(indexed), len(rows))
        self.assertEqual(len(rows), len(report["review"]))
        self.assertEqual(len({r["case_id"] for r in rows}), len(rows))
        self.assertNotIn("id:agreed", indexed)
        self.assertEqual(indexed["id:-1-2"]["next_step"], "verify_doi_then_discuss")
        self.assertEqual(indexed["id:0031"]["b_synthesis_subset"], "prior_meta_analyses")
        self.assertEqual(indexed["id:3E7"]["flags"], "different_other_notes")
        self.assertEqual(indexed["id:2024-02-03"]["flags"], "different_reasons")
        self.assertEqual(indexed["id:doi1"]["next_step"], "verify_doi")
        self.assertEqual(indexed["id:extra"]["status"], "outside_corpus")
        self.assertEqual(indexed["id:neither"]["flags"], "missing_a | missing_b")
        self.assertEqual(indexed["id:stage"]["b_decision_stage"], "full_text")
        self.assertEqual(indexed["id:citation"]["next_step"], "check_inputs_and_rerun")
        for item in report["review"]:
            row = indexed["id:" + item["record_id"]]
            self.assertRegex(row["case_id"], r"^case:[0-9a-f]{64}$")
            self.assertEqual(row["flags"].split(" | "), item["flags"])
            self.assertEqual(row["status"] == "paired", item["comparable"])
            for side in ("a", "b"):
                for key in ("decision_stage", "decision", "synthesis_subset", "exclusion_reason"):
                    self.assertEqual(row[f"{side}_{key}"], (item[side] or {}).get(key, ""))
            for key in ("action_taken", "final_decision", "final_subset", "final_reason",
                        "rationale", "adjudicator_code", "resolution_date"):
                self.assertEqual(row[key], "")
            for key, path in zip(("corpus", "a", "b", "report"), original):
                self.assertEqual(row[key + "_sha256"], "sha256:" + hashlib.sha256(original[path]).hexdigest())
            self.assertTrue(all(not cell or cell[0] not in "=-+@\t\r\n" for cell in row.values()))
        text = self.output.read_text(encoding="utf-8-sig")
        for value in ("Transit", "محطة", "قارئ", "private", "Different source", "10.9999"):
            self.assertNotIn(value, text)
        self.assertEqual({f: f.read_bytes() for f in original}, original)

    def test_repeatable_sheet_ids_and_exclusive_creation(self):
        report = comparator.compare(*self.inputs, self.stage)
        self.report.write_text(json.dumps(report), encoding="utf-8")
        self.export()
        initial = self.output
        self.output = self.root / "repeat.csv"
        self.export()
        self.assertEqual(initial.read_bytes(), self.output.read_bytes())
        self.report.write_text(json.dumps(report, indent=4, sort_keys=True), encoding="utf-8")
        self.output = self.root / "formatted.csv"
        self.export()
        first, second = read_sheet(initial), read_sheet(self.output)
        self.assertEqual([r["case_id"] for r in first], [r["case_id"] for r in second])
        self.assertNotEqual(first[0]["report_sha256"], second[0]["report_sha256"])
        for target in [initial, *self.inputs]:
            saved = target.read_bytes()
            with self.assertRaises(FileExistsError):
                worksheet.export(*self.inputs, self.stage, self.report, target)
            self.assertEqual(target.read_bytes(), saved)
        self.left[0]["notes"] = "New private annotation"
        write_csv(self.a, self.left)
        self.report.write_text(json.dumps(comparator.compare(*self.inputs, self.stage)), encoding="utf-8")
        self.output = self.root / "changed.csv"
        self.export()
        self.assertNotEqual(first[0]["case_id"], read_sheet(self.output)[0]["case_id"])

    def test_mismatched_wrong_order_and_stale_inputs_are_blocked(self):
        self.report.write_text(json.dumps(comparator.compare(*self.inputs, self.stage)), encoding="utf-8")
        for a, b, stage in ((self.b, self.a, self.stage), (self.a, self.b, "combined")):
            with self.assertRaisesRegex(comparator.Invalid, "stage"):
                worksheet.export(self.corpus, a, b, stage, self.report, self.output)
            self.assertFalse(self.output.exists())
        # A change to a note can leave all the reported vote counts unchanged.
        self.left[0]["notes"] = "Edited"
        write_csv(self.a, self.left)
        self.cli(worksheet.__file__, 2, "--report", self.report, "--output", self.output)
        self.assertFalse(self.output.exists())

    def test_forged_or_ambiguous_report_is_rejected_before_creation(self):
        actual = comparator.compare(*self.inputs, self.stage)
        raw = json.dumps(actual)
        for altered in ("{}", raw[:-1], '{"stage":"combined",' + raw[1:],
                        raw.replace('"comparable": true', '"comparable": 1', 1),
                        raw.replace('"rows_a":', r'"\u0072ows_a":1,"rows_a":', 1),
                        raw.replace('"-1-2"', '"=bad()"'), raw.replace('"include"', '"exclude"', 1),
                        json.dumps(dict(actual, review=[])), json.dumps(dict(actual, same_decision=0))):
            self.assertNotEqual(raw, altered)
            self.report.write_text(altered, encoding="utf-8")
            with self.assertRaises(comparator.Invalid):
                self.export()
            self.assertFalse(self.output.exists())

    def one_pair(self, key, right_vote):
        write_csv(self.corpus, [dict(self.refs[0], record_id=key)])
        write_csv(self.a, [dict(self.left[0], record_id=key)])
        write_csv(self.b, [dict(right_vote, record_id=key, screener_id="ب")])
        report = comparator.compare(*self.inputs, self.stage)
        self.report.write_text(json.dumps(report), encoding="utf-8")

    def test_complete_pairing_can_still_need_adjudication(self):
        self.one_pair("-1-2", self.right[0])
        self.cli(worksheet.__file__, 0, "--report", self.report, "--output", self.output)
        row, = read_sheet(self.output)
        self.assertEqual(row["flags"], "different_decisions")
        self.assertEqual(row["final_decision"], "")

    def test_empty_queue(self):
        self.one_pair("same", self.left[0])
        message = self.cli(worksheet.__file__, 0, "--report", self.report, "--output", self.output)
        self.assertIn("Header only", message)
        self.assertEqual(read_sheet(self.output), [])

    def test_reject_oversized_id_before_writing(self):
        self.one_pair("long_" + "1" * 32760, self.right[0])
        with self.assertRaisesRegex(comparator.Invalid, "cell limits"):
            self.export()
        self.assertFalse(self.output.exists())

    def test_interrupted_write_and_unsupported_publication_leave_no_partial_file(self):
        self.report.write_text(json.dumps(comparator.compare(*self.inputs, self.stage)), encoding="utf-8")
        originals = {p: p.read_bytes() for p in self.root.iterdir()}
        publish = "rename" if os.name == "nt" else "link"
        for failure in (patch.object(worksheet, "worksheet_row", side_effect=[["partial"], OSError()]),
                        patch.object(os, "fsync", side_effect=OSError()),
                        patch.object(os, publish, side_effect=OSError())):
            with failure, self.assertRaises(OSError):
                self.export()
            self.assertEqual({p: p.read_bytes() for p in self.root.iterdir()}, originals)

    def test_file_created_during_export_wins(self):
        self.one_pair("race", self.right[0])
        publish = "rename" if os.name == "nt" else "link"
        original = getattr(os, publish)

        def race(pending, destination):
            self.assertEqual(pending.parent, destination.parent)
            self.assertTrue(pending.read_bytes())
            destination.write_bytes(b"existing decisions")
            return original(pending, destination)

        with patch.object(os, publish, side_effect=race), self.assertRaises(FileExistsError):
            self.export()
        self.assertEqual(self.output.read_bytes(), b"existing decisions")
        self.assertFalse(list(self.root.glob(".worksheet-*.tmp")))


if __name__ == "__main__":
    unittest.main()
