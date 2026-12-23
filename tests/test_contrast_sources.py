"""Independent coverage checks for the pooled contrast crosswalk."""

from __future__ import annotations

import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import build_contrast_sources as trace
from scripts import reproduce

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "meta-analysis/contrast_sources.csv"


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

    def test_stale_crosswalk_fails_isolated_verification(self) -> None:
        self.assertIn("scripts/build_contrast_sources.py", reproduce.STEPS)
        self.assertIn(OUTPUT, reproduce.TABLES)
        with tempfile.TemporaryDirectory() as name:
            dirty = Path(name)
            for table in reproduce.TABLES:
                (dirty / table).parent.mkdir(exist_ok=True, parents=True)
                (dirty / table).write_bytes((ROOT / table).read_bytes())
            (dirty / OUTPUT).write_bytes(b"wrong links")
            with self.assertRaisesRegex(ValueError, "contrast_sources.csv"):
                reproduce.verify(dirty, ROOT)
            self.assertEqual((dirty / OUTPUT).read_bytes(), b"wrong links")
