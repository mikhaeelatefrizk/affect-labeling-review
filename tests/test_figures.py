"""Offline checks for the PRISMA and risk-of-bias figure inputs."""

import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from matplotlib.figure import Figure

from prisma import build_prisma as prisma
from supplementary import build_rob_figure as rob


class FigureTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.counts = prisma.load_counts(prisma.COUNTS_CSV)

    def test_historical_flow_and_legacy_text(self):
        prisma.assert_internal_consistency(self.counts)
        self.assertEqual(len(self.counts), 19)
        self.assertEqual(self.counts["total"], 100)
        # The review's nine contributions predate the eight-effect synthesis.
        self.assertEqual(self.counts["subset_psychophysiology_meta_analysis"], 9)
        output = self.tmp / "counts.txt"
        prisma.write_text_counts(self.counts, output)
        self.assertNotIn(b"\r", output.read_bytes())
        self.assertEqual(output.read_bytes(), prisma.COUNTS_TXT.read_bytes())

    def test_malformed_flow_rows_rejected(self):
        original = prisma.COUNTS_CSV.read_text(encoding="utf-8")
        rows = original.splitlines(keepends=True)
        cases = {
            "duplicate": original + rows[1],
            "missing": "".join(rows[:-1]),
            "nonnegative": original.replace(",1842,", ",-1842,"),
            "unexpected stage": original.replace("identification,", "screening,", 1),
            "malformed": original + "included,total\n",
        }
        path = self.tmp / "counts.csv"
        for message, contents in cases.items():
            with self.subTest(message=message):
                path.write_text(contents, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    prisma.load_counts(path)

    def test_flow_identities_fail_independently(self):
        for key in ("duplicates_removed", "records_excluded_at_ti_ab", "non_english",
                    "total", "subset_prior_meta_analyses"):
            with self.subTest(key=key):
                altered = self.counts.copy()
                altered[key] += 1
                with self.assertRaises(ValueError):
                    prisma.assert_internal_consistency(altered)

    def test_derived_report_preserves_unknowns_and_quoted_record_boundaries(self):
        log = self.tmp / "log.csv"
        log.write_text(
            '# Generated elsewhere\n# Search provenance\nrecord_id,decision,title\n'
            'a,include,"Title with a comma,\n# and a newline"\nb,unknown,Two\nc,unknown,Three\n',
            encoding="utf-8",
        )
        report = prisma.derived_comparison(self.counts, log)
        self.assertRegex(report, r"total in corpus\)\s*: 3\n")
        self.assertRegex(report, r"label=include\)\s*: 1\n")
        self.assertRegex(report, r"label=unknown\)\s*: 2\n")
        self.assertNotIn("today", report)

    def test_derived_report_rejects_invalid_reconstruction(self):
        path = self.tmp / "log.csv"
        for contents in ("", "a,include\na,unknown", "a,exclude", "a,", ",unknown"):
            with self.subTest(contents=contents):
                path.write_text("record_id,decision\n" + contents, encoding="utf-8")
                with self.assertRaises(ValueError):
                    prisma.derived_comparison(self.counts, path)

    def test_primary_study_coverage(self):
        with rob.ROB_CSV.open(encoding="utf-8", newline="") as fh:
            table = list(csv.DictReader(fh))
        self.assertEqual(len(table), 21)
        primary = [row for row in table if "meta-analysis" not in row["design"]]
        plotted = rob.load_studies(rob.ROB_CSV)
        self.assertEqual(len(plotted), 17)
        self.assertEqual(len(primary), len(plotted))
        self.assertEqual(Counter(row[-1] for row in plotted),
                         {"L": 7, "S": 3, "M": 4, "H": 1, "N": 2})
        pending = [name for name, _, domains, overall in plotted
                   if domains == ["N"] * 5 and overall == "N"]
        self.assertEqual(pending, ["Fitzpatrick 2019", "Matejka 2013"])
        for row, (name, _, ratings, overall) in zip(primary, plotted):
            self.assertIn(name.split()[0], row["study"])
            self.assertIn(name.split()[1], row["study"])
            expected = [rob.CODES[row[f"domain_{i}"]] for i in range(1, 6)]
            self.assertEqual(ratings, expected)
            self.assertEqual(overall, rob.CODES[row["overall"]])

    def test_ratings_follow_table_and_invalid_values_fail(self):
        path = self.tmp / "ratings.csv"
        original = rob.ROB_CSV.read_text(encoding="utf-8")
        path.write_text(original.replace(",RCT,Low,", ",RCT,High,", 1), encoding="utf-8")
        self.assertEqual(rob.load_studies(path)[0][2][0], "H")
        for altered in (
            original.replace(",RCT,Low,", ",RCT,Typo,", 1),
            original.replace(",RCT,", ",unknown design,", 1),
            original + original.splitlines()[1],
            original.replace("domain_1", "domain_2"),
        ):
            path.write_text(altered, encoding="utf-8")
            with self.assertRaises(ValueError):
                rob.load_studies(path)

    def test_figure_output_formats_and_metadata(self):
        # Inspect both drawings at the renderer boundary without overwriting figures.
        for module, data, stem in (
            (prisma, self.counts, "prisma_flow"),
            (rob, rob.load_studies(rob.ROB_CSV), "rob_summary"),
        ):
            with self.subTest(stem=stem), patch.object(Figure, "savefig") as save:
                module.render_figure(data, self.tmp)
                png, pdf = save.call_args_list
                self.assertEqual(png.args[0], self.tmp / f"{stem}.png")
                self.assertEqual(png.kwargs["dpi"], 200)
                self.assertEqual(pdf.args[0], self.tmp / f"{stem}.pdf")
                self.assertIsNone(pdf.kwargs["metadata"]["CreationDate"])


if __name__ == "__main__":
    unittest.main()
