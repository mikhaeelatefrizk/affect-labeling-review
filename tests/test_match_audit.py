"""Check the public screening audit against its source tables, independently."""

from __future__ import annotations

import csv
import tempfile
import unittest
from itertools import dropwhile
from pathlib import Path

from scripts import build_quality_report as report
from scripts import reproduce


def records(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        lines = dropwhile(lambda line: line.startswith("#"), stream)
        return list(csv.DictReader(lines, strict=True))


class MatchAuditTests(unittest.TestCase):
    def test_all_papers_and_only_linked_pmids(self) -> None:
        self.assertIn("data/screening/match_audit.csv", reproduce.TABLES)
        audit = records(report.AUDIT_CSV)
        papers = {r["bibtex_key"]: r for r in records(report.INCLUDED_CSV)}
        snapshot = {r["pmid"]: r for r in records(report.CORPUS_CSV)}
        linked = [r for r in records(report.LOG_CSV) if r["decision"] == "include"]
        self.assertEqual(len(audit), 22)
        self.assertCountEqual([r["bibtex_key"] for r in audit], papers.keys())
        self.assertCountEqual(
            [r["snapshot_pmid"] for r in audit if r["snapshot_pmid"]],
            [r["pmid"] for r in linked],
        )
        for row in audit:
            key = row["bibtex_key"]
            pmid = row["snapshot_pmid"]
            with self.subTest(key=key):
                self.assertEqual(row["snapshot_date"], "2026-05-10")
                self.assertEqual(row["subset"], papers[key]["subset"])
                for field in ("year", "doi", "title"):
                    self.assertEqual(row[field], papers[key][field])
                    self.assertEqual(
                        row["snapshot_" + field], snapshot[pmid][field] if pmid else ""
                    )
                if not pmid:
                    self.assertEqual(row["snapshot_match"], "unmatched")
                    self.assertEqual(row["review_flags"], "unmatched")
                    self.assertEqual(row["shared_title_tokens"], "")
                    self.assertEqual(row["union_title_tokens"], "")
                elif row["snapshot_match"] == "doi_exact":
                    self.assertTrue(row["doi"])
                    self.assertEqual(row["doi"].lower(), row["snapshot_doi"].lower())
                else:
                    self.assertEqual(key, "matejka2013")

    def test_match_limits_are_visible_without_rewriting_the_source(self) -> None:
        rows = {r["bibtex_key"]: r for r in records(report.AUDIT_CSV)}
        flags = {
            k: r["review_flags"]
            for k, r in rows.items()
            if r["snapshot_pmid"] and r["review_flags"]
        }
        self.assertEqual(
            flags,
            {
                "plaisted2022": "year_difference",
                "matejka2013": "title_only",
                "burklund2024": "title_tokens_differ",
            },
        )
        year = rows["plaisted2022"]
        self.assertEqual((year["year"], year["snapshot_year"]), ("2022", "2021"))
        title = rows["matejka2013"]
        self.assertEqual(title["doi"], "")
        self.assertEqual(title["snapshot_doi"], "10.3389/fpsyg.2013.00260")
        self.assertEqual(title["snapshot_match"], "title_jaccard_1.00")
        variant = rows["burklund2024"]
        self.assertEqual(variant["shared_title_tokens"], "11")
        self.assertEqual(variant["union_title_tokens"], "12")
        summary = report.OUT_MD.read_text(encoding="utf-8")
        for key, flag in flags.items():
            self.assertIn(f"`{key}` | {rows[key]['snapshot_pmid']} |", summary)
            self.assertIn(f"`{flag}`", summary)

    def test_stale_note_with_valid_key_prefix_cannot_create_a_link(self) -> None:
        # A substring search for the shorter key used to accept this alteration.
        old = b"bibtex_key=kircanski2012)"
        log = report.LOG_CSV.read_bytes()
        self.assertEqual(log.count(old), 1)
        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / report.LOG_CSV.name
            stale.write_bytes(log.replace(old, b"bibtex_key=kircanski2012_extra)"))
            with self.assertRaisesRegex(ValueError, "offline join"):
                report.audit_matches(report.INCLUDED_CSV, report.CORPUS_CSV, stale)
