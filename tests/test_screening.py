"""Offline screening regressions. Run python -m unittest discover -s tests."""

import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from scripts import build_derived_screening_log as build
from scripts import validate_screening_log as check


class ScreeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = check.load_schema()
        cls.includes = build.read_included(build.INCLUDED_CSV)
        rows, comments = build.read_table(build.CORPUS_CSV, build.CORPUS_FIELDS)
        cls.provenance = comments[0]
        by_pmid = {row["pmid"]: row for _, row in rows}
        cls.sample = [
            by_pmid["17576282"],  # Lieberman, exact DOI
            by_pmid["23675363"],  # Matejka, DOI missing in included_papers.csv
            by_pmid["42092438"],  # unmatched
        ]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.corpus = Path(tmp.name) / "derived_corpus.csv"
        self.log = Path(tmp.name) / "derived_screening_log.csv"
        self.included = Path(tmp.name) / "included_papers.csv"
        self.hand = Path(tmp.name) / "human.csv"

    def write_corpus(self, records):
        with self.corpus.open("w", encoding="utf-8", newline="") as fh:
            fh.write(self.provenance + "\r\n")
            writer = csv.DictWriter(fh, fieldnames=build.CORPUS_FIELDS)
            writer.writeheader()
            writer.writerows(records)

    def validate_sample(self, records):
        build.write_log(self.log, records, ["# Test"])
        with patch.object(build, "CORPUS_CSV", self.corpus):
            return check.validate_file(self.log, self.schema)[2]

    def test_release_snapshot(self):
        rows, valid, errors, counts = check.validate_file(build.OUT_CSV, self.schema)
        self.assertFalse(errors, errors[:3])
        self.assertEqual((rows, valid), (3892, 3892))
        self.assertEqual((counts["include"], counts["unknown"]), (14, 3878))
        self.assertEqual(len(self.includes), 22)
        log, _ = build.read_table(build.OUT_CSV, build.LOG_FIELDS)
        notes = [r["notes"] for _, r in log if r["decision"] == "include"]
        self.assertEqual(sum("doi_exact" in note for note in notes), 13)
        self.assertEqual(sum("title_jaccard_1.00 (bibtex_key=matejka2013)" in n for n in notes), 1)

    def test_rebuild_is_deterministic_and_preserves_metadata(self):
        self.write_corpus(self.sample)
        rows, preamble = build.derive(self.corpus, build.INCLUDED_CSV)
        build.write_log(self.log, rows, preamble)
        first = self.log.read_bytes()
        build.write_log(self.log, *build.derive(self.corpus, build.INCLUDED_CSV))
        self.assertEqual(first, self.log.read_bytes())
        self.assertNotIn(b"\r", first)
        self.assertEqual([r["decision"] for r in rows], ["include", "include", "unknown"])
        self.assertEqual({r["screening_date"] for r in rows}, {"2026-05-10"})
        self.assertIn("doi_exact (bibtex_key=lieberman2007)", rows[0]["notes"])
        self.assertIn("title_jaccard_1.00 (bibtex_key=matejka2013)", rows[1]["notes"])
        self.assertEqual(rows[2]["synthesis_subset"], "")
        self.assertFalse(self.validate_sample(rows))

    def test_count_preserving_label_and_metadata_changes_fail(self):
        self.write_corpus(self.sample)
        rows, _ = build.derive(self.corpus, build.INCLUDED_CSV)
        for key, value in [
            ("decision", "unknown"), ("synthesis_subset", "behavioral_self_report"),
            ("notes", "incorrect key"), ("abstract", "altered"),
            ("title", "edited"), ("pmid", "1234"), ("record_id", "pub-1234"),
            ("screening_date", "2026-05-11"),
        ]:
            with self.subTest(key=key):
                changed = [dict(rows[0], **{key: value}), *rows[1:]]
                self.assertTrue(self.validate_sample(changed))
        # Exchange the labels including their evidence. Every marginal count
        # stays the same and each row by itself still passes the JSON Schema.
        fields = ["decision", "notes", "synthesis_subset"]
        swapped = [dict(r) for r in rows]
        for key in fields:
            swapped[0][key], swapped[2][key] = swapped[2][key], swapped[0][key]
        self.assertIn("offline join", " ".join(self.validate_sample(swapped)))

    def test_no_silent_record_loss_or_fabricated_exclusion(self):
        self.write_corpus(self.sample)
        rows, _ = build.derive(self.corpus, build.INCLUDED_CSV)
        self.assertIn("missing corpus", " ".join(self.validate_sample(rows[:2])))
        self.assertIn("duplicate record_id", " ".join(self.validate_sample(rows + rows[:1])))
        for decision in ("exclude", "unscreened", "maybe"):
            changed = rows[:2] + [dict(rows[2], decision=decision, exclusion_reason="off_topic")]
            self.assertTrue(self.validate_sample(changed))
        self.assertTrue(self.validate_sample(rows[:2] + [dict(rows[2], exclusion_reason="non_english")]))

    def test_partial_and_ambiguous_input_fails_before_overwrite(self):
        self.log.write_text("previous release", encoding="utf-8")
        for alteration in (
            {"pmid": ""}, {"pmid": self.sample[0]["pmid"]},
            {"record_id": "pub-123"}, {"title": "   "}, {"doi": "10.bad/name"},
            {"year": "180"}, {"source_database": "other"}, {"doi": self.sample[0]["doi"]},
        ):
            with self.subTest(alteration=alteration):
                self.write_corpus([self.sample[0], dict(self.sample[-1], **alteration)])
                with self.assertRaises(ValueError):
                    build.write_log(self.log, *build.derive(self.corpus, build.INCLUDED_CSV))
                self.assertEqual(self.log.read_text(), "previous release")

    def test_canonical_keys_and_dois_are_unique_and_complete(self):
        first, *rest = self.includes
        for includes in [
            rest, [*rest, rest[0]], [*rest, dict(first, doi=rest[0]["doi"].upper())],
            [*rest, dict(first, subset="prior_meta_analyses")],
        ]:
            with self.subTest(length=len(includes)):
                with self.included.open("w", newline="", encoding="utf-8") as fh:
                    writer = csv.DictWriter(fh, fieldnames=build.INCLUDED_FIELDS)
                    writer.writeheader()
                    writer.writerows(includes)
                with self.assertRaises(ValueError):
                    build.read_included(self.included)

    def test_title_cannot_override_conflicting_doi(self):
        self.write_corpus([dict(self.sample[0], doi="10.9999/different")])
        rows, _ = build.derive(self.corpus, build.INCLUDED_CSV)
        self.assertEqual(rows[0]["decision"], "unknown")

    def test_swapped_included_dois_do_not_silently_exchange_pmids(self) -> None:
        # Both real records remain unique and the marginal DOI match count
        # would stay at two, even though each link points at the wrong paper.
        rows, _ = build.read_table(build.CORPUS_CSV, build.CORPUS_FIELDS)
        selected = [r for _, r in rows if r["pmid"] in {"22902568", "25795524"}]
        self.write_corpus(selected)
        _, _, matched = build.derive_with_matches(self.corpus, build.INCLUDED_CSV)
        self.assertEqual(matched["kircanski2012"], ("22902568", "doi_exact"))
        self.assertEqual(matched["niles2015"], ("25795524", "doi_exact"))
        first, second = selected
        first["doi"], second["doi"] = second["doi"], first["doi"]
        self.write_corpus(selected)
        with self.assertRaisesRegex(ValueError, "DOI and title"):
            build.derive_with_matches(self.corpus, build.INCLUDED_CSV)

    def test_schema_examples_and_csv_types(self):
        validator = Draft202012Validator(self.schema, format_checker=FormatChecker())
        for example in self.schema["examples"]:
            validator.validate(example)
        row = build.read_table(check.TEMPLATE, build.LOG_FIELDS)[0][0][1]
        for key, value in [
            ("year", "0000"), ("year", "2.01"), ("title", " "), ("pmid", "1a"),
            ("doi", "10.example/foo"), ("record_id", "abc!"), ("decision", "decided"),
            ("screening_date", "2026-02-29"), ("synthesis_subset", ""),
            ("exclusion_reason", "off_topic"),
        ]:
            with self.subTest(key=key, value=value):
                self.assertTrue(check.validate_row(dict(row, **{key: value}), validator, 7))

    def test_empty_and_malformed_csv_files_fail(self):
        header = "record_id,title,decision\n"
        for text in (
            "", "# Missing header\n", header, "record_id,title\nid,title\n",
            "record_id,title,title,decision\nid,a,b,unknown\n",
            "record_id,title,decision,extra\nid,a,unknown,value\n",
            header + "id,a\n", header + "id,a,unknown,extra\n",
            header + 'id,"unclosed,unknown\n',
        ):
            with self.subTest(text=text):
                self.hand.write_text(text, encoding="utf-8")
                errors = check.validate_file(self.hand, self.schema)[2]
                self.assertTrue(errors)

    def test_missing_files_and_incomplete_hand_log_fail_cli(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(["validate", str(self.log)]), 1)
            self.assertEqual(check.main(["validate", str(self.hand)]), 1)
            self.assertEqual(check.main(["validate", str(check.TEMPLATE)]), 0)
            self.hand.write_bytes(check.TEMPLATE.read_bytes())
            self.assertEqual(check.main(["validate", str(self.hand)]), 1)

    def human_rows(self):
        common = {"decision_stage": "title_abstract", "screening_date": "2026-06-30", "screener_id": "reader-A"}
        return [
            dict(common, record_id="a", title="Transit times", pmid="101", doi="10.1234/Bus",
                 decision="include", synthesis_subset="behavioral_self_report"),
            dict(common, record_id="b", title="Transit fares", decision="exclude", exclusion_reason="off_topic"),
        ]

    def test_new_hand_log_has_no_historical_quota(self):
        build.write_log(self.hand, self.human_rows(), ["# Fictional"])
        output = io.StringIO()
        with patch.object(check, "load_canonical_counts", side_effect=AssertionError), redirect_stdout(output):
            self.assertEqual(check.main(["validate", str(self.hand)]), 0)
        for result in ("Coverage not checked", "rows: 2, valid: 2", "stage:title_abstract: 2",
                       "reason:off_topic: 1", "subset:behavioral_self_report: 1"):
            self.assertIn(result, output.getvalue())
        # The saved reconstruction still has independent historical guards.
        historic = {"total": 2, "subset_a": 1}
        self.assertFalse(check.reconcile_with_prisma({"include": 1}, historic, self.log))
        self.assertTrue(check.reconcile_with_prisma({}, historic, self.log))
        self.assertTrue(check.reconcile_with_prisma({"include": 2, "subset:a": 2}, historic, self.log))

    def test_hand_log_requires_final_decisions_and_human_provenance(self):
        first, second = self.human_rows()
        for changes in ({"decision": "unknown", "synthesis_subset": ""}, {"synthesis_subset": ""},
                        {"screener_id": " "}, {"screener_id": "derived_pubmed_2026"},
                        {"screener_id": "manuscript_extract_2026"}, {"decision_stage": ""},
                        {"screening_date": ""}, {"screening_date": "2026-02-29"}):
            with self.subTest(changes=changes):
                build.write_log(self.hand, [dict(first, **changes), second], ["# Fictional"])
                rows, valid, errors, counts = check.validate_file(self.hand, self.schema)
                self.assertTrue(errors)
                self.assertEqual((rows, valid, counts["include"]), (2, 1, 0))
        build.write_log(self.hand, [first, dict(second, exclusion_reason="")], ["# Fictional"])
        self.assertTrue(check.validate_file(self.hand, self.schema)[2])

    def test_candidate_coverage_checks_each_log_without_requiring_agreement(self):
        self.corpus.write_text("record_id,title,pmid,doi\na,Transit times,101,10.1234/bus\nb,Transit fares,,\n",
                               encoding="utf-8")
        first, second = self.human_rows()
        build.write_log(self.hand, [second, first], ["# Reader A"])
        other = self.hand.with_name("other.csv")
        declined = dict(first, decision="exclude", synthesis_subset="", exclusion_reason="off_topic")
        build.write_log(other, [dict(row, screener_id="reader-B") for row in (declined, second)], ["# Reader B"])
        args = ["validate", "--corpus", str(self.corpus), str(self.hand), str(other)]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(check.main(args), 0)
        self.assertEqual(output.getvalue().count("Coverage verified for 2 candidate IDs and titles"), 2)
        build.write_log(other, [declined], ["# Missing a decision"])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(args), 1)

    def test_hand_log_nonprinting_fields_and_reserved_aliases(self):
        first, second = self.human_rows()
        first["screener_id"] = second["screener_id"] = "مراجع أ\u200f"
        build.write_log(self.hand, [first, second], ["# Fictional"])
        self.assertFalse(check.validate_file(self.hand, self.schema)[2])
        for changes in ({"screener_id": "\u200f"}, {"screener_id": "manuscript_extract_2026\u200f"},
                        {"screener_id": "derived_pubmed_\u200b2026"}, {"title": "\u200e"},
                        {"doi": "10.1234/\u200b"}, {"exclusion_reason": "other", "notes": "\u200f"}):
            with self.subTest(changes=changes):
                build.write_log(self.hand, [first, dict(second, **changes)], ["# Fictional"])
                rows, valid, errors, _ = check.validate_file(self.hand, self.schema)
                self.assertEqual((rows, valid), (2, 1))
                self.assertTrue(errors)
                self.assertNotIn("مراجع", str(errors))
                self.assertNotIn("\u200f", str(errors))
        for record in ("a\u200b,Bus,1,", "a,\u200f,1,", "a,Bus,1\u200e,", "a,Bus,1,10.1234/\u200b"):
            with self.subTest(record=record), self.assertRaises(ValueError):
                self.corpus.write_text("record_id,title,pmid,doi\n" + record + "\n", encoding="utf-8")
                check.load_candidates(self.corpus)

    def test_matching_totals_do_not_establish_coverage(self):
        self.corpus.write_text("record_id,title,pmid,doi\na,Transit times,101,10.1234/bus\nb,Transit fares,,\n",
                               encoding="utf-8")
        candidates = check.load_candidates(self.corpus)
        first, second = self.human_rows()
        for changed, message in (({"record_id": "z"}, "absent"), ({"title": second["title"]}, "title differs"),
                                 ({"doi": "10.1234/other"}, "doi differs"), ({"pmid": "102"}, "pmid differs"),
                                 ({"record_id": "b"}, "duplicate record_id")):
            with self.subTest(changed=changed):
                build.write_log(self.hand, [dict(first, **changed), second], ["# Fictional"])
                issues = check.validate_file(self.hand, self.schema, candidates=candidates)[2]
                self.assertIn(message, " ".join(issues))
        for text in ("record_id,title\na,First\na,Second\n", "record_id,title\n,No ID\n",
                     "record_id,title\na,  \n", "record_id,title,decision\na,Title,include\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.corpus.write_text(text, encoding="utf-8")
                check.load_candidates(self.corpus)
        for reserved in (check.TEMPLATE, build.OUT_CSV):
            self.assertTrue(check.validate_file(reserved, self.schema, candidates=candidates)[2])


if __name__ == "__main__":
    unittest.main()
