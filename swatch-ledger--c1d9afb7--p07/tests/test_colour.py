import unittest
from pathlib import Path

from colour_difference import delta_e_00


class ColourDifferenceTests(unittest.TestCase):
    def test_all_published_pairs_in_both_orders(self):
        fixture = Path(__file__).with_name("sharma-wu-dalal.tsv")
        rows = fixture.read_text().splitlines()
        self.assertEqual(len(rows), 34)
        for index, row in enumerate(rows, 1):
            values = list(map(float, row.split()))
            ref, sample, expected = values[:3], values[3:6], values[6]
            for left, right in [(ref, sample), (sample, ref)]:
                with self.subTest(pair=index, left=left):
                    self.assertAlmostEqual(delta_e_00(left, right), expected, delta=0.00005)

    def test_identical_neutral(self):
        self.assertEqual(delta_e_00((0, 0, 0), (0, 0, 0)), 0)

    def test_colour_science_documentation_example(self):
        value = delta_e_00([48.99183622, -0.10561667, 400.65619925],
                           [50.65907324, -0.11671910, 402.82235718])
        self.assertAlmostEqual(value, 1.6709303, places=6)

    def test_high_precision_antipodal_fixtures(self):
        import csv
        with Path(__file__).with_name("antipodes.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 10)
        for row in rows:
            first = (50, float(row["a1"]), float(row["b1"]))
            second = (50, float(row["a2"]), float(row["b2"]))
            for left, right in [(first, second), (second, first)]:
                with self.subTest(left=left, right=right):
                    self.assertAlmostEqual(delta_e_00(left, right), float(row["delta_e_00"]), delta=2e-12)
