import csv
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from math import dist
from pathlib import Path

import numpy as np

from oracle import expectations
from quadrat import (BOUNDARIES, DESIGNS, PATTERNS, choose_plots, effort, estimate,
                     make_map, occupancy_counts, read_map, rng_for, survey)


ROOT = Path(__file__).parent


class LandscapeTests(unittest.TestCase):
    def test_margin_invariance_including_zero_and_high_density(self):
        counts = [0, 1, 18, 63, 64]
        for pattern, boundary in itertools.product(PATTERNS, BOUNDARIES):
            with self.subTest(pattern=pattern, boundary=boundary):
                a = make_map(8, counts, pattern, boundary, rng_for(9))
                np.testing.assert_array_equal(a.sum(axis=0), counts)
                np.testing.assert_array_equal(a, make_map(8, counts, pattern, boundary, rng_for(9)))

    def test_heavy_and_homogeneous_have_equal_incidence_budgets(self):
        with (ROOT / "examples/margins.csv").open() as f:
            records = list(csv.DictReader(f))
        for margin in ("homogeneous", "heavy"):
            counts = occupancy_counts(margin)
            np.testing.assert_array_equal(counts, [int(r[margin]) for r in records])
            self.assertEqual(3072, counts.sum())
        self.assertGreater(np.ptp(occupancy_counts("heavy")), 200)

    def test_reject_invalid_inputs(self):
        for counts in ([1.5], [-1], [17], []):
            with self.assertRaises(ValueError):
                make_map(4, counts, "patch1", "torus", rng_for(1))
        for side, n, design in [(4, 1, "nearest"), (4, 17, "uniform"),
                                (4, 6, "stratified"), (5, 4, "stratified")]:
            with self.assertRaises(ValueError):
                choose_plots(side, n, design, "fixed", rng_for(1))

    def test_design_constraints_and_nearest_order(self):
        for design, edge in itertools.product(DESIGNS, BOUNDARIES):
            selected = choose_plots(16, 16, design, edge, rng_for(42))
            self.assertEqual(16, len(set(selected)))
            self.assertTrue(all(0 <= i < 256 for i in selected))
            if design == "stratified":
                self.assertEqual(16, len(set((selected // 16 // 4) * 4 + selected % 16 // 4)))
            if design == "nearest":
                def distance_to_start(i):
                    x, y = i % 16, i // 16
                    a, b = selected[0] % 16, selected[0] // 16
                    offsets = [-16, 0, 16] if edge == "torus" else [0]
                    return min(dist((x, y), (a+u, b+v)) for u in offsets for v in offsets)
                measured = list(map(distance_to_start, selected))
                self.assertEqual(measured, sorted(map(distance_to_start, range(256)))[:16])

    def test_wrapped_effort(self):
        sites = np.array([3, 0])
        self.assertEqual((1., 1.), effort(sites, 4, "torus"))
        self.assertEqual((3., 3.), effort(sites, 4, "fixed"))


class EstimationTests(unittest.TestCase):
    def test_classic_chao_branches(self):
        self.assertEqual(5.5, estimate(np.array([1, 1, 2, 3]), 4)["chao2"])
        self.assertEqual(5.25, estimate(np.array([1, 1, 1, 0]), 4)["chao2"])
        self.assertEqual(1., estimate(np.array([0, 1]), 4)["chao2"])
        self.assertEqual(0., estimate(np.array([0, 0]), 4)["jack1"])

    def test_exhaustive_sampling_compares_with_closed_form_and_delete_one_jackknife(self):
        field, side, _ = read_map(ROOT / "examples/meadow.csv")
        acc = []
        for pair in itertools.combinations(range(side**2), 2):
            sites = np.array(pair)
            sample = field[sites]
            result = survey(field, side, sites, "fixed")
            # Enumerate two leave-one-plot-out richness counts, independently.
            jack = 2 * result["observed"] - sum(np.count_nonzero(row) for row in sample) / 2
            self.assertEqual(result["jack1"], jack)
            acc.append([result[k] for k in ("observed", "q1", "q2")])
        expected = expectations(side**2, [4, 4, 8, 0], 2)
        np.testing.assert_allclose(np.mean(acc, axis=0), expected, rtol=0, atol=1e-10)

    def test_empty_community_defined_point_estimates_and_undefined_coverage(self):
        f = np.zeros((4, 3), dtype=bool)
        r = survey(f, 2, np.array([0, 1]), "torus")
        self.assertEqual((0, 0, 0), (r["truth"], r["observed"], r["chao2"]))
        self.assertIsNone(r["species_fraction"])
        self.assertIsNone(r["incidence_coverage"])


class InputTests(unittest.TestCase):
    def test_complete_grid_and_absent_columns(self):
        field, _, names = read_map(ROOT / "examples/meadow.csv")
        self.assertEqual("Absent", names[-1])
        self.assertEqual([4, 4, 8, 0], field.sum(axis=0).tolist())

    def test_reject_ragged_duplicate_missing_and_invalid_records(self):
        bad = ["x,y,a,a\n0,0,1,1\n", "x,y,a\n0,0,2\n", "x,y,a\n0,0\n",
               "x,y,a\n0,0,1\n0,0,0\n", "x,y,a\n0,0,1\n1,0,1\n",
               "x,y,a\n-1,0,1\n", "x,y,a\n", "x,y,a\n0,1,1\n",
               "x,y,a\n0,0,\n"]
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "map.csv"
            for s in bad:
                f.write_text(s)
                with self.subTest(data=s), self.assertRaises(ValueError):
                    read_map(f)

    def test_actual_cli_survey_and_error(self):
        cli = [sys.executable, "-B", str(ROOT / "quadrat.py")]
        example = subprocess.run(cli + ["--map", str(ROOT / "examples/meadow.csv"),
                                        "--plots", "4", "--seed", "42"],
                                 check=True, text=True, capture_output=True)
        self.assertEqual(json.loads((ROOT / "examples/meadow-survey.json").read_text()),
                         json.loads(example.stdout))
        bad = subprocess.run(cli + ["--counts", "8,-1"], text=True, capture_output=True)
        self.assertEqual(2, bad.returncode)
        self.assertIn("occupancies", bad.stderr)


if __name__ == "__main__":
    unittest.main()
