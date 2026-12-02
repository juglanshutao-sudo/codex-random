import json
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOOL = HERE / "rotor.py"


def row(name, r, m, w=1):
    return {"id": name, "reference": np.asarray(r, dtype=float).tolist(), "measured": np.asarray(m, dtype=float).tolist(), "weight": w}


def invoke(obs, *options):
    return subprocess.run([sys.executable, "-B", str(TOOL), "-", "--json", *options],
                          input=json.dumps({"observations": obs}), capture_output=True, text=True)


class RotorChecks(unittest.TestCase):
    def solve(self, obs, *options):
        result = invoke(obs, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_acts_reference_to_measured(self):
        case = [row("x", [2, 0, 0], [0, 4, 0]), row("y", [0, 1, 0], [-1, 0, 0])]
        fit = self.solve(case, "--leave-one-out")
        expected = [[0,-1,0],[1,0,0],[0,0,1]]
        np.testing.assert_allclose(fit["rotation_matrix"], expected, atol=1e-13)
        self.assertEqual(fit["status"], "resolved")
        self.assertLess(fit["mean_loss"], 1e-25)
        self.assertEqual([x["status"] for x in fit["leave_one_out"]], ["numerically_tied"] * 2)

    def test_single_axis_witness(self):
        fit = self.solve([row("axis",[1,0,0],[0,1,0])])
        self.assertEqual(fit["status"], "numerically_tied")
        alt = fit["alternate"]
        self.assertGreater(alt["separation_deg"], 179.9999)
        self.assertLess(alt["mean_loss"], 1e-25)
        np.testing.assert_allclose(np.array(alt["rotation_matrix"]) @ [1,0,0], [0,1,0], atol=1e-12)

    def test_weighted_reflection_and_svd(self):
        rng = np.random.default_rng(172)
        for ref, meas in [(np.eye(3), np.diag([1,1,-1])),
                          (rng.normal(size=(7,3)), rng.normal(size=(7,3)))]:
            weights = np.arange(1,len(ref)+1)
            obs = [row(str(i), r, m, int(w)) for i,(r,m,w) in enumerate(zip(ref,meas,weights))]
            fit = self.solve(obs)
            r = ref / np.linalg.norm(ref,axis=1)[:,None]
            m = meas / np.linalg.norm(meas,axis=1)[:,None]
            u, _, vt = np.linalg.svd((m.T * weights) @ r)
            signs = [1,1,np.linalg.det(u @ vt)]
            expected = (u * signs) @ vt
            np.testing.assert_allclose(expected,fit["rotation_matrix"],atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(fit["rotation_matrix"]), 1)
            self.assertAlmostEqual(fit["mean_loss"],fit["spectral_minimum"],places=12)

    def test_weak_geometry(self):
        obs = [row("u",[1,0,0],[1,0,0]),row("v",[1,.0001,0],[1,.0001,0])]
        self.assertEqual(self.solve(obs)["status"],"weakly_constrained")

    def test_bad_direction(self):
        r = invoke([row("mist",[0,0,0],[1,0,0])])
        self.assertEqual(r.returncode, 2)
        self.assertIn("mist",r.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
