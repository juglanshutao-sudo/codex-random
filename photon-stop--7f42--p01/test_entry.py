import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from model import Operator
from photon import run_case


class EntryChecks(unittest.TestCase):
    def test_extreme_finite_psf_and_exact_count_totals(self):
        counts = np.full((4, 4), 2**60, dtype=np.int64)
        train = counts - 1
        valid = counts - train
        with np.errstate(over="raise"):
            op = Operator(counts.shape, np.full((3, 3), 1e308))
        self.assertAlmostEqual(float(op.transfer[0, 0].real), 1.)
        with tempfile.TemporaryDirectory() as tmp, patch("photon.plot_case"), contextlib.redirect_stdout(io.StringIO()):
            output = Path(tmp)
            run_case((counts, train, valid, None), op, 1., output, "large finite inputs")
            info = json.loads((output / "selection.json").read_text())
            self.assertEqual(info["total_counts"], 2**64)
            self.assertEqual(info["fit_counts"], 2**64 - 16)
            self.assertEqual(info["validation_counts"], 16)
            with np.load(output / "images.npz") as data:
                np.testing.assert_allclose(data["reconstruction"], counts)

    def test_empty_validation_has_earliest_stop(self):
        # The sum of a reprojected one-photon image is constant. Roundoff in
        # that sum must never select a later stop when no photons were held out.
        fit = np.zeros((13, 12), dtype=np.int64)
        fit[0, 3] = 1
        empty = np.zeros_like(fit)
        with tempfile.TemporaryDirectory() as tmp, patch("photon.plot_case"), contextlib.redirect_stdout(io.StringIO()):
            out = Path(tmp)
            run_case((fit, fit, empty, None), Operator.gaussian(fit.shape, 1.8), 1., out, "one photon")
            selection = json.loads((out/"selection.json").read_text())
            self.assertEqual(selection["selected"], 1)
            self.assertTrue(selection["ranking_flags"])
            with np.load(out/"images.npz") as data:
                np.testing.assert_array_equal(data["train"] + data["validation"], fit)


if __name__ == "__main__":
    unittest.main()
