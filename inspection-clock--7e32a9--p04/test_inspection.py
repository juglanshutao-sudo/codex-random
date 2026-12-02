import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import inspection


class InspectionTests(unittest.TestCase):
    def test_hand_computed_targets(self):
        self.assertEqual(inspection.targets("binary", 2), (2, 2.5, 1))
        self.assertEqual(inspection.targets("binary", 8), (2, 2.5, 11 / 6))
        self.assertEqual(inspection.targets("fixed", 2), (2, 2, None))
        self.assertEqual(inspection.targets("fixed", 3), (2, 2, 2))

    def test_exponential_target_matches_independent_quadrature(self):
        import math

        for horizon in (0.0001, 0.25, 2, 8, 50):
            midpoint = [(i + .5) * horizon / 10000 for i in range(10000)]
            weights = [(horizon - x) * math.exp(-x / 2) for x in midpoint]
            expected = sum(x * w for x, w in zip(midpoint, weights)) / sum(weights)
            self.assertAlmostEqual(inspection.targets("exponential", horizon)[2], expected, places=5)

    def test_trace_keeps_crossing_interval_out_of_complete_data(self):
        class Scripted(random.Random):
            def __init__(self):
                self.draws = iter([.9, .5, .9, .1, .1])

            def random(self):
                return next(self.draws)

        picked, complete = inspection.trace("binary", 3, Scripted())
        self.assertEqual((picked, complete), (1, [1]))

    def test_reproducible_run_and_raw_reconciliation(self):
        result = inspection.run(["binary"], [2], 1000, 8, 6194)
        self.assertEqual(result, inspection.run(["binary"], [2], 1000, 8, 6194))
        case = result["cases"][0]
        for name, summary in case["estimates"].items():
            self.assertEqual(sum(summary["bins"]), summary["count"])
            self.assertEqual(sum(b[name]["count"] for b in case["replicates"]), summary["count"])
        self.assertEqual(case["estimates"]["complete"]["mean"], 1)
        self.assertAlmostEqual(case["estimates"]["clock"]["mean"], 2.5, delta=.06)

    def test_cli_exports_raw_json_and_rejects_invalid_window(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.json"
            args = [sys.executable, "inspection.py", "--distribution", "fixed",
                    "--window", "2", "--replicates", "3", "--trajectories", "4"]
            subprocess.run([*args, "--output", str(path)], check=True, capture_output=True)
            case = json.loads(path.read_text())["cases"][0]
            self.assertEqual(len(case["replicates"]), 3)
            self.assertEqual(case["estimates"]["complete"]["count"], 0)
            rejected = subprocess.run([*args, "--window", "nan"], capture_output=True)
            self.assertEqual(rejected.returncode, 2)


if __name__ == "__main__":
    unittest.main()
