"""Negative controls for the isolated reproduction command."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import reproduce


class ReproductionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.saved = self.root / "saved"
        self.new = self.root / "new"
        for folder in (self.saved, self.new):
            for name in reproduce.TABLES:
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_bytes(b"expected\n")

    def test_stale_output_is_not_overwritten(self):
        path = self.saved / "data/QUALITY_REPORT.md"
        path.write_bytes(b"stale")
        with self.assertRaisesRegex(ValueError, "QUALITY_REPORT"):
            reproduce.verify(self.saved, self.new)
        self.assertEqual(path.read_bytes(), b"stale")

    def test_missing_output_fails_without_git(self):
        (self.saved / "meta-analysis/leave_one_study_out.csv").unlink()
        with self.assertRaisesRegex(ValueError, "leave_one_study_out"):
            reproduce.verify(self.saved, self.new)

    def test_stale_estimator_and_influence_tables_are_rejected(self):
        for name in ("estimator_intervals_v1.csv", "study_influence_v1.csv",
                     "source_sensitivity_v1.csv"):
            with self.subTest(name=name):
                path = self.saved / "meta-analysis" / name
                original = path.read_bytes()
                path.write_bytes(b"out of date")
                with self.assertRaisesRegex(ValueError, name):
                    reproduce.verify(self.saved, self.new)
                self.assertEqual(path.read_bytes(), b"out of date")
                path.write_bytes(original)

    def test_stale_sensitivity_table_fails_verification(self):
        path = self.saved / "meta-analysis/assumption_sensitivity.csv"
        path.write_bytes(b"stale assumptions")
        with self.assertRaisesRegex(ValueError, "assumption_sensitivity.csv"):
            reproduce.verify(self.saved, self.new)
        self.assertEqual(path.read_bytes(), b"stale assumptions")

    def test_audit_changes_fail_without_overwriting_the_saved_file(self) -> None:
        path = self.saved / "data/screening/match_audit.csv"
        path.write_bytes(b"stale linkage")
        with self.assertRaisesRegex(ValueError, "match_audit.csv"):
            reproduce.verify(self.saved, self.new)
        self.assertEqual(path.read_bytes(), b"stale linkage")

    def test_damaged_figures_fail(self):
        for name in ("image.png", "image.pdf"):
            path = self.root / name
            path.write_bytes(b"%PDF-1.5")
            with self.assertRaises((ValueError, OSError)):
                reproduce.check_figure(path)

    def test_only_inputs_and_offline_steps_are_staged(self):
        self.assertFalse(set(reproduce.INPUTS) & set(reproduce.TABLES + reproduce.FIGURES))
        self.assertNotIn("scripts/build_derived_corpus.py", reproduce.STEPS)
        with patch("scripts.reproduce.subprocess.run") as run:
            scratch = self.root / "scratch"
            reproduce.render(reproduce.ROOT, scratch)
        self.assertEqual(run.call_count, len(reproduce.STEPS))
        self.assertTrue(all(not (scratch / item).exists() for item in reproduce.TABLES))
        self.assertTrue(all((scratch / item).is_file() for item in reproduce.INPUTS))

    def test_failed_build_preserves_files(self):
        with patch.object(reproduce, "ROOT", self.saved), \
             patch.object(reproduce, "render", side_effect=ValueError("simulated failure")), \
             patch("sys.argv", ["reproduce.py", "build"]), \
             patch("sys.stderr"):
            self.assertEqual(reproduce.main(), 1)
        for name in reproduce.TABLES:
            self.assertEqual((self.saved / name).read_bytes(), b"expected\n")
