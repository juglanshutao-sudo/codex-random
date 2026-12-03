import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parent


class FollowupTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(PROJECT/"run.py"), *map(str, args)],
                              text=True, capture_output=True)

    def test_paired_errors_hand_calculation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root/"input.csv"
            with data.open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["k","design","risk","repeat","carry","model","estimable","error"])
                for design, values in (("cyclic", [2, 1, None, 2, None]),
                                       ("williams", [1, 2, 3, None, None])):
                    for i, e in enumerate(values):
                        w.writerow([4, design, .2, i, "spike", "adjusted", int(e is not None), e])
            dest = root/"report"
            proc = self.run_cli("paired", "--estimates", data, "--out", dest)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with (dest/"paired-summary.csv").open() as f:
                r = next(csv.DictReader(f))
            self.assertEqual([int(r[x]) for x in ("both","only_cyclic","only_williams","neither")],
                             [2,1,1,1])
            self.assertAlmostEqual(float(r["mean_squared_error_difference"]), 0)
            self.assertAlmostEqual(float(r["paired_mcse"]), 3)
            self.assertAlmostEqual(float(r["rmse_cyclic"]), (2.5)**.5)

    def test_grid_has_first_spike_reversal_and_prefix_counterexample(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"grid"
            proc = self.run_cli("sensitivity", "--out", dest)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with (dest/"carry-grid.csv").open() as f:
                grid = list(csv.DictReader(f))
            self.assertEqual(len(grid), 2*(4*6+5*10))
            for row in grid:
                self.assertAlmostEqual(float(row["omitted_bias"]), float(row["formula_bias"]))
            for row in grid:
                if (row["spike"],row["first"],row["last"]) == ("0","0",str(int(row["k"])-1)):
                    expected = 1/int(row["k"]) if row["design"]=="williams" else 0
                    self.assertAlmostEqual(float(row["omitted_bias"]), expected)
            with (dest/"prefix-summary.csv").open() as f:
                got = {(int(r["k"]),r["design"],int(r["periods"])):int(r["adjusted_estimable"])
                       for r in csv.DictReader(f)}
            self.assertEqual([got[4,d,3] for d in ("cyclic","williams")], [6,0])
            self.assertEqual([got[5,d,2] for d in ("cyclic","williams")], [0,10])
