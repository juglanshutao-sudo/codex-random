from pathlib import Path
import unittest

from compare import compare
from firn import read_history


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_history(Path(__file__).resolve().parents[1]/'examples/drift-ridge.csv')

    def test_mass_and_motion_of_marker(self):
        rows = compare(self.rows, 2014, [0., .5, 1., 2.])
        for r in rows:
            self.assertEqual(r.column_mass_kg_m2, 7420)
            self.assertEqual(r.layer_mass_kg_m2, 340)
        for weak, strong in zip(rows, rows[1:]):
            self.assertGreater(weak.layer_top_m, strong.layer_top_m)
            self.assertGreater(weak.column_base_m, strong.column_base_m)
            self.assertLess(weak.layer_density_kg_m3, strong.layer_density_kg_m3)
        self.assertAlmostEqual(rows[0].layer_density_kg_m3, 315)

    def test_missing_marker_and_invalid_forcing(self):
        for year, scale in [(2013,1.),(1930,1.),(2014,-1.),(2014,float('nan'))]:
            with self.subTest(year=year, scale=scale), self.assertRaises(ValueError):
                compare(self.rows, year, [scale])


if __name__ == '__main__':
    unittest.main()
