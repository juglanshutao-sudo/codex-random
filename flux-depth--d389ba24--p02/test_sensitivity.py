import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from physics import Inversion, observation_matrix
from sensitivity import ACTUAL, depth_sweep, resolution_matrix


class SensitivityTests(unittest.TestCase):
    def test_resolution_against_augmented_least_squares(self):
        a=observation_matrix(.004)
        solver=Inversion(a)
        strength=6e-5
        eye=np.eye(len(a))
        r=resolution_matrix(solver, strength)
        sources=eye[:, [0,13,59]]
        direct=np.linalg.lstsq(np.vstack((a,strength*eye)),
                               np.vstack((a@sources,np.zeros_like(sources))),rcond=None)[0]
        np.testing.assert_allclose(r[:,[0,13,59]],direct,atol=1e-12)
        np.testing.assert_allclose(r,r.T,atol=1e-12)

    def test_matched_depth_repeats_original_results(self):
        here=Path(__file__).parent
        def keyed(path, depth_col):
            with path.open() as f:
                return {(r["shape"],r["method"],r["sigma_K"],r["seed"]): float(r["relative_l2"])
                        for r in csv.DictReader(f) if float(r[depth_col])==ACTUAL}
        with TemporaryDirectory() as t:
            out=Path(t)
            depth_sweep(out)
            old=keyed(here/"evidence"/"trials.csv","depth_m")
            matched=keyed(out/"depth-trials.csv","assumed_m")
            self.assertEqual(old.keys(),matched.keys())
            self.assertEqual(len(old),216)
            np.testing.assert_allclose(list(old.values()),[matched[k] for k in old],rtol=1e-8,atol=1e-11)
