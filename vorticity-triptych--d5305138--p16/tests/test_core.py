import tempfile
import unittest
from pathlib import Path
import numpy as np
from tidal.core import Fluid, Config
from tidal.score import make_score


class CoreContract(unittest.TestCase):
    def test_random_projection_and_closed_faces(self):
        sim = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        rng = np.random.default_rng(1824)
        sim.u[:] = rng.normal(size=sim.u.shape)
        sim.v[:] = rng.normal(size=sim.v.shape)
        sim.enforce_boundaries()
        before = np.linalg.norm(sim.divergence()[sim.fluid])
        sim.project(0.02)
        after = np.linalg.norm(sim.divergence()[sim.fluid])
        self.assertLess(after, 1e-8)
        self.assertLess(after / before, 1e-8)
        self.assertEqual(float(np.max(np.abs(sim.u[~sim.open_u]))), 0.0)
        self.assertEqual(float(np.max(np.abs(sim.v[~sim.open_v]))), 0.0)

    def test_manufactured_gradient_is_removed(self):
        sim = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        y, x = np.indices((27, 48), dtype=float)
        phi = np.sin(x * 0.13) + np.cos(y * 0.21) + x * y / 700
        sim.u[:, 1:-1] = np.diff(phi, axis=1) / sim.h
        sim.v[1:-1] = np.diff(phi, axis=0) / sim.h
        sim.enforce_boundaries()
        sim.project(1.0)
        self.assertLess(np.max(np.abs(sim.u)), 1e-8)
        self.assertLess(np.max(np.abs(sim.v)), 1e-8)

    def test_same_seed_and_checkpoint(self):
        cfg = Config(nx=48, ny=27, dye_scale=1)
        score = make_score(seed=1139)
        a, b = Fluid(cfg, score), Fluid(cfg, score)
        for _ in range(24):
            a.step()
            b.step()
        self.assertEqual(a.state_hash(), b.state_hash())
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'checkpoint.npz'
            a.save(path)
            resumed = Fluid.load(path)
            for _ in range(24):
                a.step()
                resumed.step()
            self.assertEqual(a.state_hash(), resumed.state_hash())

    def test_gate_opens_and_remaining_boundary_is_closed(self):
        sim = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        initial = int(sim.fluid.sum())
        sim.set_geometry(0.52)
        self.assertGreater(int(sim.fluid.sum()), initial)
        for _ in range(8):
            sim.step()
        self.assertTrue(all(np.isfinite(a).all() for a in (sim.u, sim.v, sim.p, sim.dye)))
        self.assertEqual(float(np.max(np.abs(sim.u[~sim.open_u]))), 0.0)
        self.assertEqual(float(np.max(np.abs(sim.v[~sim.open_v]))), 0.0)

if __name__ == '__main__':
    unittest.main()
