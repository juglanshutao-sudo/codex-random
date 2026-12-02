import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from sections import SectionModel, load_radii, tv


class SectionTests(unittest.TestCase):
    def test_345_triangle(self):
        model = SectionModel([3, 5], [0, 3, 5])
        np.testing.assert_allclose(model.columns, [[1, .2], [0, .8]])
        np.testing.assert_allclose(model.predict([.5, .5]), [.5, .5])
        output = model.report([2, 4])
        np.testing.assert_allclose(output["methods"]["corrected"]["number_fractions"], [.5, .5], atol=1e-7)
        for bounds in output["same_prediction_ranges"]:
            np.testing.assert_allclose([bounds["min"], bounds["max"]], [.5, .5])

    def test_threshold_overall_conditioning(self):
        m = SectionModel([2, 4], [1.2, 2, 4])
        # P(section >= 2) / P(section >= 1.2), using geometry in the original population.
        ratio = (np.sqrt(16 - 4) * .7) / (1.6 * .3 + np.sqrt(16 - 1.44) * .7)
        self.assertAlmostEqual(m.predict([.3, .7])[1], ratio)
        np.testing.assert_allclose(m.columns.sum(axis=0), [1, 1])

    def test_degenerate_witnesses_and_scale(self):
        for scale in [1, 1e-8, 1e7]:
            m = SectionModel(np.array([1, 1.4, 2, 3]) * scale, np.array([0, 1.5, 3]) * scale)
            y = m.predict([.35, .25, .25, .15])
            bounds = m.equivalent_populations(y)
            self.assertGreater(bounds[0]["max"] - bounds[0]["min"], .7)
            for row in bounds:
                for endpoint in ["min_population", "max_population"]:
                    self.assertLess(tv(m.predict(row[endpoint]), y), 1e-8)

    def test_boundary_one_class_and_one_bin(self):
        m = SectionModel([1], [0, .5, 1])
        self.assertEqual(m.report([0, .5, 1])["observed_bin_counts"], [1, 2])
        m = SectionModel([1, 3], [0, 3])
        r = m.report([0, 2, 3])
        np.testing.assert_allclose(r["methods"]["nearest"]["number_fractions"], [2/3, 1/3])
        self.assertEqual([(b["min"], b["max"]) for b in r["same_prediction_ranges"]], [(0, 1)]*2)

    def test_failure_paths(self):
        for radii, bins in [([0, 2], [0, 2]), ([2, 1], [0, 2]), ([1, 3], [1, 3]),
                            ([1, 3], [0, 2]), ([1, 3], [0, 1, 1, 3])]:
            with self.assertRaises(ValueError):
                SectionModel(radii, bins)
        m = SectionModel([1, 3], [.8, 2, 3])
        for data in [[], [.3], [3.1], [np.nan], [np.inf]]:
            with self.assertRaises(ValueError):
                m.report(data)

    def test_csv_contract_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sections.csv"
            cmd = [sys.executable, "sections.py", str(path), "--radii", "3,5", "--edges", "0,3,5"]
            for body in ["diameter\n1\n", "section_radius\n1,2\n", "section_radius\noops\n"]:
                path.write_text(body)
                with self.assertRaises(ValueError):
                    load_radii(path)
            path.write_text("section_radius\n")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("nonempty", result.stderr)
            path.write_text("section_radius\n2\n4\n")
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(result.stdout)["input_n"], 2)


if __name__ == "__main__":
    unittest.main()
