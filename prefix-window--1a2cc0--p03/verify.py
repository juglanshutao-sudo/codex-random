"""Independent numerical and CLI checks. Run with python verify.py."""
import cmath
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from receiver import CHANNELS, HOLDOUT, Transmission, qpsk


class ReceiverChecks(unittest.TestCase):
    def test_independent_transform(self):
        n, cp, eps = 17, 7, -0.19
        symbols = qpsk(n, 81)
        sample = [[sum(x*cmath.exp(2j*math.pi*j*k/n) for k,x in enumerate(block))/n
                   for j in range(n)] for block in symbols]
        stream = sum((s[-cp:]+s for s in sample), [])
        tx = Transmission(symbols, cp, HOLDOUT)
        for offset in (-5,-1,0,1,6):
            start = n+2*cp+offset
            window = [sum(g*stream[t-d] for d,g in HOLDOUT)*cmath.exp(2j*math.pi*eps*t/n)
                      for t in range(start, start+n)]
            direct = [sum(y*cmath.exp(-2j*math.pi*k*j/n) for j,y in enumerate(window)) for k in range(n)]
            np.testing.assert_allclose(tx.observe(offset, eps).observed, direct, atol=2e-13)

    def test_true_and_near_nulls(self):
        symbols = qpsk(32, 73)
        notch = Transmission(symbols, 8, CHANNELS["null"]).observe(0, 0)
        self.assertEqual(notch.metrics["masked_bins"], "4,12,20,28")
        self.assertEqual(sum(abs_err is None for abs_err in notch.bin_errors), 4)
        self.assertEqual(Transmission(symbols, 8, CHANNELS["deep"]).active.sum(), 32)

    def test_full_prefix_and_small_fft(self):
        tx = Transmission(qpsk(2,0), 2, ((1,2j),))
        self.assertEqual(tx.safe, (-1,1))
        for off in (-1,0,1):
            self.assertLess(tx.observe(off,-0.5).metrics["evm_oracle"], 1e-13)

    def test_cli_tables_and_bad_inputs(self):
        entry = Path(__file__).with_name("experiment.py")
        def call(*args):
            return subprocess.run([sys.executable,str(entry),*args],capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as tmp:
            table = Path(tmp)/"bins.csv"
            first = call("measure","--carriers",str(table))
            self.assertEqual(first.returncode,0,first.stderr)
            with table.open() as stream:
                bins = list(csv.DictReader(stream))
            self.assertEqual(len(bins),32)
            measured = (sum(float(r["timing_abs_error"])**2 for r in bins)/32)**0.5
            self.assertAlmostEqual(measured,json.loads(first.stdout)["evm_timing"])
            self.assertEqual(first.stdout,call("measure").stdout)
            for args in (["--cp","-1"],["--n","0"],["--offset","1000"],["--cfo","nan"],
                         ["--tap","0:inf"],["--tap","0:1","--tap","0:-1"]):
                self.assertEqual(call("measure",*args).returncode,2)
            fail = call("sweep","--span","2","1","--out",str(Path(tmp)/"bad.csv"))
            self.assertEqual(fail.returncode,2)
            self.assertFalse((Path(tmp)/"bad.csv").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
