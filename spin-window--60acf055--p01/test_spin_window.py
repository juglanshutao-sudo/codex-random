import csv
import gzip
import io
from fractions import Fraction
from analytic_check import verify
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spin_window import (KERNELS, Ring, InfiniteTemperatureBand, advance,
                         window_label, window_order, classify_float)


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
        self.assertEqual(window_label((0, 0), 0), "0")
        self.assertEqual(window_label((10, 10), 10), "10")
        self.assertEqual(window_label((11, 11), 10), "")
        self.assertEqual(window_label((4, 11), 10), "uncertain[4,>T]")
        self.assertEqual(window_order((4, 7), (6, 6), 10), "undetermined")
        self.assertEqual(classify_float(0.5+2e-16, 0.5, 5, 30), "near")

    def test_zero_beta_equality_with_full_fraction_oracle(self):
        n = 5
        ring = Ring(n, 0)
        for kernel in KERNELS:
            for eps in (0.5, math.nextafter(0.5, 0), math.nextafter(0.5, 1)):
                source = 31
                p = [Fraction(int(s == source)) for s in range(2**n)]
                exact = InfiniteTemperatureBand(ring, source, kernel, eps)
                tv_labels = []
                for t in range(61):
                    ref = (abs(sum(v*e/n for v, e in zip(p, ring.bonds))),
                           abs(sum(v*(2*s.bit_count()-n)/n for s, v in enumerate(p))),
                           sum(abs(v-Fraction(1, 2**n)) for v in p)/2)
                    labels = tuple("out" if v > eps else "in" for v in ref)
                    self.assertEqual(exact.labels(), labels)
                    tv_labels.append(labels[-1])
                    # Enumerate paths for every vertex, independently of Hamming shells.
                    next_p = [sum(p[s ^ (1<<j)] for j in range(n))/n for s in range(2**n)]
                    p = [(v+w)/2 for v, w in zip(p, next_p)] if kernel == "heatbath" else next_p
                    exact.advance()
                if kernel == "metropolis":
                    last_out = max(i for i, v in enumerate(tv_labels) if v == "out")
                    self.assertEqual(last_out, 60 if eps < 0.5 else 3)

    def test_positive_temperature_boundary_is_reported(self):
        ring = Ring(5, 0.45)
        epsilon = 1-ring.pi[31]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"case"
            subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("spin_window.py")),
                            "-L", "5", "--beta-j", ".45", "--steps", "0", "--epsilon",
                            str(epsilon), "--out", str(path)], capture_output=True, check=True)
            with (path/"summary.csv").open() as source:
                for row in csv.DictReader(source):
                    self.assertEqual(row["tv_t"], "uncertain[0,>T]")
            with gzip.open(path/"curves.csv.gz", "rt") as source:
                self.assertTrue(all(row["tv_band"] == "near" for row in csv.DictReader(source)))

    def test_independent_correlation_audit_detects_corrupted_energy(self):
        script = Path(__file__).with_name("spin_window.py")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"case"
            subprocess.run([sys.executable, "-B", str(script), "-L", "5", "--beta-j", ".45",
                            "--initial", "10110", "--steps", "12", "--out", str(path)],
                           capture_output=True, check=True)
            verify(path, io.StringIO())
            curve = path/"curves.csv.gz"
            with gzip.open(curve, "rt") as f:
                reader = csv.DictReader(f)
                names, rows = reader.fieldnames, list(reader)
            rows[-1]["energy"] = str(float(rows[-1]["energy"]) + 0.001)
            with gzip.open(curve, "wt") as f:
                writer = csv.DictWriter(f, names)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "discrepancies"):
                verify(path, io.StringIO())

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
