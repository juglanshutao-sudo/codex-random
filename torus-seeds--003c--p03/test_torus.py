import unittest
from math import dist
from itertools import combinations, product

from torus import sample, accepts


class GeometryTest(unittest.TestCase):
    def test_seam(self):
        first = (0.01, 0.5)
        self.assertFalse(accepts(first, (0.99, 0.5), 0.05))
        self.assertTrue(accepts(first, (0.91, 0.5), 0.05))

    def test_generated_pair_distances_by_translated_tiles(self):
        for method in ("bridson", "global"):
            result = sample(method, seed=4100, radius=0.12, budget=400, k=8)
            points = result.at(result.attempts)
            self.assertGreater(len(points), 12)
            for a, b in combinations(points, 2):
                nearest = min(dist(a, (b[0] + dx, b[1] + dy))
                              for dx, dy in product((-1, 0, 1), repeat=2))
                self.assertGreaterEqual(nearest, 0.12 - 1e-12)

    def test_prefix_cost_and_seed(self):
        for method in ("global", "bridson"):
            short = sample(method, 14, 0.08, 60, 8)
            long = sample(method, 14, 0.08, 800, 8)
            self.assertEqual(short.at(short.attempts), long.at(short.attempts))
            self.assertEqual(len(short.at(1)), 1)
            self.assertLessEqual(short.attempts, 60)

class MetricsTest(unittest.TestCase):
    def test_lattice_reference_and_translation(self):
        import numpy as np
        from measures import audit, power
        lattice = np.array([(i/8, j/8) for i in range(8) for j in range(8)])
        metrics = audit(lattice)
        self.assertAlmostEqual(metrics["min_pair"], 0.125)
        self.assertAlmostEqual(metrics["hole"], 2**0.5/16)
        self.assertLess(metrics["low_power"], 1e-20)
        self.assertGreater(metrics["sector_cv"], 1.0)
        spec = power(lattice)
        self.assertAlmostEqual(spec[20, 12], 64)
        shifted = (lattice + [0.2351, 0.7754]) % 1
        np.testing.assert_allclose(spec, power(shifted), atol=1e-11)

    def test_seam_witness(self):
        from measures import audit
        metrics = audit([(0.01, 0.5), (0.99, 0.5), (0.5, 0.5)])
        self.assertAlmostEqual(metrics["min_pair"], 0.02)
        self.assertAlmostEqual(metrics["min_seam_pair"], 0.02)

    def test_actual_cost_after_exhaustion(self):
        from experiment import paired_run
        paired, points = paired_run(10, 0.24, 3, [1, 5000])
        local, uniform = paired[-2:]
        self.assertLess(local["attempted"], 5000)
        self.assertEqual(local["attempted"], uniform["attempted"])
        self.assertEqual(uniform["at_cap_count"], len(sample("global", 10, 0.24, 5000, 3).points))
        self.assertEqual(paired[0]["count"], 1)


class WorkflowTest(unittest.TestCase):
    def test_cli_emits_loadable_and_repeatable_outputs(self):
        import csv
        from pathlib import Path
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            root = Path(directory)
            cmd = [sys.executable, "-B", "experiment.py", "--caps", "20", "100",
                   "--seeds", "2", "--output", directory]
            subprocess.run(cmd, check=True, capture_output=True)
            first = {p.name: p.read_bytes() for p in root.iterdir()}
            self.assertEqual(set(first), {"trials.csv", "points.csv", "summary.csv",
                                          "settings.csv", "comparison.png"})
            self.assertTrue(first["comparison.png"].startswith(b"\x89PNG"))
            with (root / "trials.csv").open() as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 8)
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(first, {p.name: p.read_bytes() for p in root.iterdir()})
