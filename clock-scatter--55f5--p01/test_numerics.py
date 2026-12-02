import csv
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from clockscatter import Trace


def reference(samples, m, stride):
    terms = []
    for start in range(0, len(samples) - 2*m + 1, stride):
        block = samples[start:start+2*m]
        if None in block:
            continue
        delta = (sum(map(Fraction, block[m:])) - sum(map(Fraction, block[:m]))) / m
        terms.append(delta*delta/2)
    return float(sum(terms) / len(terms)) if terms else None


class PrecisionTests(unittest.TestCase):
    def test_underflow_before_averaging(self):
        for trace in ([0., 2**-536]*3, [0., 1e-160]*2048):
            self.assertEqual(Trace(trace).estimate(1).avar, reference(trace,1,1))

    def test_overflow_before_averaging(self):
        for trace in ([0., 2e154, 2e154, 2e154], [1e155]+[0.]*1000):
            self.assertEqual(Trace(trace).estimate(1).avar, reference(trace,1,1))

    def test_exact_cancellation(self):
        for exponent in (0, 100, 1015):
            trace = [x * 2.**exponent for x in (0,0,0,1,2,-3)]
            for method in ("overlap","aligned"):
                self.assertEqual(Trace(trace).estimate(3,method).avar,0.)

    def test_nondyadic_block_and_mixed_dynamic_range(self):
        for trace in ([1.,-2.,3.,3.,2.,-2.],
                      [1e300,1e-140,-1e300,0.,2e-140,0.]):
            self.assertEqual(Trace(trace).estimate(3).avar,reference(trace,3,1))

    def test_large_integer_offset(self):
        self.assertEqual(Trace([2**80, 2**80+1]).estimate(1).avar, 0.5)

    def test_cli_boundary(self):
        script = Path(__file__).with_name("clockscatter.py")
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"trace.csv"
            for values in ([0.,2e154,2e154,2e154], [0.,2**-536]*3, [0.,1e308]):
                with path.open("w",newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(("index","y"))
                    writer.writerows(enumerate(values))
                proc = subprocess.run([sys.executable,"-B",script,"analyze",path,"--m","1"],
                                      capture_output=True,text=True)
                if values == [0.,1e308]:
                    self.assertEqual(proc.returncode,2)
                    self.assertIn("rescale",proc.stderr)
                else:
                    self.assertEqual(proc.returncode,0)
                    rows = list(csv.DictReader(proc.stdout.splitlines()))
                    self.assertEqual([float(r["avar"]) for r in rows],[reference(values,1,1)]*2)
