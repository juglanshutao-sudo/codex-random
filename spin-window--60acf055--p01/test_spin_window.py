import csv
import gzip
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spin_window import KERNELS, Ring, advance, settle


class RingTest(unittest.TestCase):
    def test_three_site_hand_solution(self):
        r = Ring(3, math.log(2))
        self.assertEqual(r.bonds, [-3, 1, 1, 1, 1, 1, 1, -3])
        self.assertAlmostEqual(r.eq_energy, -15/19)
        for name, flip in zip(KERNELS, (1/16, 1/17)):
            prob = advance([0]*7+[1], r.transition(name))
            for i, value in enumerate(prob):
                expected = {3: flip/3, 5: flip/3, 6: flip/3, 7: 1-flip}.get(i, 0)
                self.assertAlmostEqual(expected, value)

    def test_reversible_stationary_stochastic(self):
        for n in (3, 5, 8):
            for beta in (0, 0.3, 0.7, 1.0, 10):
                r = Ring(n, beta)
                for name in KERNELS:
                    rows = r.transition(name)
                    matrix = list(map(dict, rows))
                    for s, row in enumerate(rows):
                        self.assertAlmostEqual(sum(p for _, p in row), 1)
                        for other, p in row:
                            self.assertGreaterEqual(p, 0)
                            self.assertAlmostEqual(r.pi[s]*p, r.pi[other]*matrix[other][s])
                    self.assertLess(max(abs(p-q) for p, q in zip(advance(r.pi, rows), r.pi)), 1e-14)

    def test_temperature_zero_coupling_dynamics(self):
        n = 5
        r = Ring(n, 0)
        for name in KERNELS:
            rows = r.transition(name)
            p = [0.0]*len(rows)
            p[-1] = 1
            for t in range(35):
                m, tv = r.observe(p)[1:5:3]
                if name == "heatbath":
                    self.assertAlmostEqual(m, (1-1/n)**t)
                else:
                    self.assertGreaterEqual(tv, 0.5-1e-14)
                    self.assertTrue(all(v == 0 for i, v in enumerate(p)
                                        if (i.bit_count()-n-t) % 2))
                p = advance(p, rows)

    def test_window_boundaries(self):
        self.assertEqual(settle(-1, 0), 0)
        self.assertEqual(settle(9, 10), 10)
        self.assertIsNone(settle(10, 10))

    def test_cli_full_distribution_and_input_preservation(self):
        script = Path(__file__).with_name("spin_window.py")
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"demo"
            command = [sys.executable, "-B", str(script), "-L", "3", "--beta-j", "0",
                       "--initial", "101", "--steps", "3", "--all-states", "--out", str(out)]
            subprocess.run(command, capture_output=True, check=True)
            with gzip.open(out/"states.csv.gz", "rt") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2*4*8)
            self.assertEqual([r["bits"] for r in rows if r["kernel"] == "heatbath"
                              and r["step"] == "0" and float(r["probability"]) == 1], ["101"])
            before = (out/"summary.csv").read_bytes()
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
            self.assertEqual(before, (out/"summary.csv").read_bytes())
            invalid = command.copy()
            invalid[invalid.index("101")] = "11"
            invalid[-1] = str(Path(temp)/"bad")
            self.assertEqual(subprocess.run(invalid, capture_output=True).returncode, 2)
            self.assertFalse(Path(invalid[-1]).exists())


if __name__ == "__main__":
    unittest.main()
