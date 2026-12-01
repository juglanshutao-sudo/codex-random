import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def cli(*args):
    return subprocess.run([sys.executable, "cable.py", *args], capture_output=True, text=True)


class CableExperiment(unittest.TestCase):
    def test_crossing_exactly_at_sample(self):
        from cable import crossings_for, study_case
        resolution = 0.00010559151962712399
        series = [study_case(100, 12, r, resolution) for r in (.042, .043, .044)]
        self.assertEqual(series[1]["difference"], 0)
        for samples in (series, series[:2], series[1:]):
            roots = crossings_for(samples, 100, 12, resolution)
            self.assertEqual([root["root"] for root in roots], [.043])

    def test_known_horizontal_force(self):
        r = cli("forward", "--span", "400", "--weight", "2", "--force", "4000")
        self.assertEqual(r.returncode, 0, r.stderr)
        sag = json.loads(r.stdout)["sag_m"]
        self.assertAlmostEqual(sag, 2000 * (math.cosh(.1) - 1), places=10)
        r = cli("infer", "--span", "400", "--weight", "2", "--sag", str(sag),
                "--error", str(sag))
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertAlmostEqual(data["exact_H_N"], 4000, places=9)
        self.assertIsNone(data["H_at_low_sag_N"])
        self.assertEqual(data["interval_status"], "unbounded_above")
        self.assertLess(data["H_at_high_sag_N"], 4000)

    def test_taut_limit(self):
        r = cli("infer", "--span", "100", "--weight", "2", "--sag", "1e-9")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(math.isclose(json.loads(r.stdout)["exact_H_N"], 2.5e12, rel_tol=1e-12))

    def test_invalid_inputs(self):
        for param, value in [("--span", "nan"), ("--sag", "0"), ("--error", "-1")]:
            args = dict([("--span", "1"), ("--weight", "1"), ("--sag", ".1"), ("--error", "0")])
            args[param] = value
            r = cli("infer", *(x for pair in args.items() for x in pair))
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)

    def test_experiment(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "run")
            r = cli("study", "--out", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            summary = json.loads((out / "summary.json").read_text())
            self.assertTrue(summary["joint_hypothesis_supported"])
            self.assertEqual(summary["n_cases"], 3552)
            with (out / "crossings.csv").open() as f:
                roots = list(csv.DictReader(f))
            self.assertEqual(len(roots), 12)
            for root in roots:
                self.assertLess(float(root["grid_lo"]), float(root["root"]))
                self.assertLess(float(root["root"]), float(root["grid_hi"]))
            self.assertLess(summary["max_projected_control_rel"], 1e-12)
            self.assertLess(summary["max_closure_rel"], 1e-12)


if __name__ == "__main__":
    unittest.main()
