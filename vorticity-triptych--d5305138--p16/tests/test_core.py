import tempfile
import unittest
from pathlib import Path
import numpy as np
from tidal.core import Fluid, Config
from tidal.score import make_score


class CoreContract(unittest.TestCase):
    def test_invalid_recipe_parameters_fail_before_simulation(self):
        for collection,key,value in (('forces','radius',0),('emitters','colour',2),('emitters','period',0)):
            with self.subTest(collection=collection,key=key):
                recipe=make_score()
                recipe[collection][0][key]=value
                with self.assertRaises(ValueError):
                    Fluid(Config(nx=48,ny=27,dye_scale=1),recipe)

    def test_recipe_gate_geometry_controls_actual_mask(self):
        original = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        recipe = make_score()
        recipe['geometry'].update(gate_x=.3, gate_width=.08)
        changed = Fluid(Config(nx=48, ny=27, dye_scale=1), recipe)
        self.assertGreater(int((~changed.fluid).sum()), int((~original.fluid).sum()))
        x = np.nonzero(~changed.fluid)[1]
        self.assertAlmostEqual(float((x+.5).mean()/48), .3, delta=1/48)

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

    def test_checkpoint_across_aperture_topology_change(self):
        sim = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        for _ in range(575):
            sim.step()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'before-gate.npz'
            sim.save(path)
            copy = Fluid.load(path)
            for _ in range(40):
                sim.step()
                copy.step()
            self.assertEqual(sim.components, 1)
            self.assertEqual(sim.state_hash(), copy.state_hash())

    def test_gate_opens_and_remaining_boundary_is_closed(self):
        sim = Fluid(Config(nx=48, ny=27, dye_scale=1), make_score())
        initial = int(sim.fluid.sum())
        sim.frame = 576
        for _ in range(8):
            sim.step()
        self.assertGreater(int(sim.fluid.sum()), initial)
        self.assertTrue(all(np.isfinite(a).all() for a in (sim.u, sim.v, sim.p, sim.dye)))
        self.assertEqual(float(np.max(np.abs(sim.u[~sim.open_u]))), 0.0)
        self.assertEqual(float(np.max(np.abs(sim.v[~sim.open_v]))), 0.0)

if __name__ == '__main__':
    unittest.main()
