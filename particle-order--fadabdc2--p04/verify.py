"""Independent acceptance cases for the inverse CDF and its physical observable."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from resampling import ancestor_indices


class ResamplingTests(unittest.TestCase):
    def test_shared_offset_alternating_and_sorted(self):
        n = 16
        x = np.tile([19., 23.], n // 2)
        w = np.tile([0.5, 1.5], n // 2) / n
        for order, expected in [(np.arange(n), [21., 23.]), (np.argsort(x), [22., 22.])]:
            result = []
            for offset in (0.25, 0.75):
                idx = ancestor_indices(w[order], np.full(n, offset), "systematic")
                result.append(np.mean(x[order][idx]))
            self.assertEqual(result, expected)

    def test_inverse_cdf_skips_zero_mass_including_at_boundary(self):
        w = np.array([0., 0.25, 0., 0.75])
        u = np.array([0., 0.249, 0.25, np.nextafter(1., 0.)])
        np.testing.assert_equal(ancestor_indices(w, u, "multinomial"), [1, 1, 3, 3])

    def test_exact_rational_boundaries(self):
        from boundaries import probes, rational_reference

        observations = list(probes())
        self.assertEqual(len(observations), 144)
        self.assertTrue(all(row[4] == 0 for row in observations))
        # Mixed zeros, non-dyadic cutoffs, extreme exponent ranges and 2-D trials.
        for w in ([1., 0., 2., 3., 0.], [1e308, 0., 1e-300, 1e308, 0.],
                  [np.nextafter(0., 1.), np.nextafter(0., 1.), 0., 0., 0.]):
            u = np.array([0., np.nextafter(0.5, 0.), 0.5, np.nextafter(0.5, 1.), np.nextafter(1., 0.)])
            for method in ("stratified", "systematic", "multinomial"):
                inputs = np.stack([np.roll(u,k) for k in range(len(u))])
                expected = np.stack([rational_reference(w,row,method) for row in inputs])
                np.testing.assert_equal(ancestor_indices(w,inputs,method), expected)

    def test_uniform_and_point_mass(self):
        u = np.array([0.43, 0.78, 0.01, 0.99])
        for method in ("stratified", "systematic"):
            np.testing.assert_equal(ancestor_indices(np.ones(4), u, method), np.arange(4))
        for method in ("stratified", "systematic", "multinomial"):
            np.testing.assert_equal(ancestor_indices([0., 0., 1., 0.], u, method), [2]*4)


class StudyTests(unittest.TestCase):
    def test_phase_stress_and_replay(self):
        from experiment import HERE
        from stress import run
        from stress_audit import check

        evidence = HERE / "evidence"
        check(evidence)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            run(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (evidence / path.name).read_bytes(), path.name)

    def test_saved_evidence_and_clean_replay(self):
        from audit import check
        from experiment import HERE, run

        evidence = HERE / "evidence"
        check(evidence)
        self.assertEqual(subprocess.check_output([sys.executable, "-B", HERE / "spike.py"]),
                         (evidence / "v0.csv").read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            run(HERE / "config.json", output)
            for path in output.iterdir():
                if path.name == "run.json":
                    actual = json.loads(path.read_text())
                    original = json.loads((evidence / path.name).read_text())
                    for field in ("config", "generator", "seed_derivation"):
                        self.assertEqual(actual[field], original[field])
                else:
                    self.assertEqual(hashlib.sha256(path.read_bytes()).digest(),
                                     hashlib.sha256((evidence / path.name).read_bytes()).digest(), path.name)


if __name__ == "__main__":
    unittest.main()
