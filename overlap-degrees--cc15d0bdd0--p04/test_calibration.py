import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy import signal, stats

import welch_lab as lab
from tail_reference import WeightedChiSquare, eigenvalues


class DistributionChecks(unittest.TestCase):
    def test_equal_weights_match_chi_squared(self):
        law = WeightedChiSquare(np.ones(16))
        for p in (.025, .975):
            self.assertAlmostEqual(law.quantile(p), stats.chi2.ppf(p,16)/16, places=8)

    def test_colored_moments_and_cdf_tolerance(self):
        window = signal.get_window("hann",lab.L)
        eigen = eigenvalues(window,32,0,.98,lab.N,lab.FS)
        mean, var = lab.gaussian_moments(window,32,0,.98)
        np.testing.assert_allclose([eigen.sum(),2*np.sum(eigen**2)], [mean,var],rtol=1e-12)
        nominal = WeightedChiSquare(eigen)
        tighter = WeightedChiSquare(eigen, tolerance=1e-11)
        for q in (.31, .345, 2.085, 2.117):
            self.assertLess(abs(nominal.cdf(q)-tighter.cdf(q)),1e-9)
        self.assertGreater(.025-nominal.cdf(.31),.009)


class ArchiveChecks(unittest.TestCase):
    def invoke(self, path, *args):
        argv = ["welch_lab.py","--out",str(path),"--trials","3",*args]
        with patch.object(sys,"argv",argv),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            lab.main()

    def test_reuse_and_interrupted_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"sample"
            with patch.object(lab,"make_figure",side_effect=RuntimeError("plot failed")),self.assertRaises(RuntimeError):
                self.invoke(out)
            self.assertFalse(out.exists())
            self.assertEqual(list(Path(temp).iterdir()),[])
            self.invoke(out,"--seed","314","--all-estimates")
            with self.assertRaises(SystemExit) as error:
                self.invoke(out,"--trials","2","--seed","101")
            self.assertEqual(error.exception.code,2)
            self.assertEqual(json.loads((out/"study.json").read_text())["seed"],314)
            with np.load(out/"all_estimates.npz") as f:
                self.assertEqual(f["white_hann_75"].shape,(3,4))
