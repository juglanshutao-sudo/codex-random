"""Reproducible checks independent of saved reports. Python standard unittest."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from numpy.testing import assert_allclose
from string_modes import assemble, make_mesh, solve, symbol_ratio, validate_nodes

HERE = Path(__file__).resolve().parent


class ModelTests(unittest.TestCase):
    def test_boundary_lumping(self):
        K, M, D = assemble([0, .25, 1])
        assert_allclose(K, [[16/3]])
        assert_allclose(M, [[1/3]])
        assert_allclose(D, [[1/2]])

    def test_all_modes_vs_symbol(self):
        for n in (2, 8, 17, 32):
            for a in (0., .33, .5, 1.):
                s = solve(make_mesh(n), 9., a)
                assert_allclose(s.fe/s.exact, symbol_ratio(np.pi*s.mode/n,a), rtol=1e-11)
                self.assertLess(max(s.residual), 1e-12)

    def test_positive_definite_and_units(self):
        x = make_mesh(16, 2., .5)
        for matrix in assemble(x):
            self.assertTrue(np.all(np.linalg.eigvalsh(matrix) > 0))
        s = solve(x, 15., .5)
        assert_allclose(solve(3*x, 6., .5).fe, (6/15)/3*s.fe)
        assert_allclose(s.exact, s.mode*15/4)

    def test_fixed_and_fractional_modes(self):
        for a, target in [(0.,2),(.5,4),(1.,2)]:
            fine = solve(make_mesh(96), 1., a)
            coarse = solve(make_mesh(48), 1., a)
            p = np.log2(abs(coarse.error[1]/fine.error[1]))
            self.assertAlmostEqual(p, target, delta=.05)
            self.assertAlmostEqual(fine.error[47], coarse.error[23], places=12)
        for eps in (.25, .5):
            fine = solve(make_mesh(96, epsilon=eps), 1., .5)
            coarse = solve(make_mesh(48, epsilon=eps), 1., .5)
            self.assertAlmostEqual(np.log2(abs(coarse.error[1]/fine.error[1])), 4., delta=.1)
            flipped = solve(make_mesh(96, epsilon=-eps), 1., .5)
            assert_allclose(fine.fe, flipped.fe, rtol=1e-11)

    def test_invalid_geometry_and_weights(self):
        for x in ([0,0,1], [0,1,float("nan")], [1,2,3], [[0,1,2]]):
            with self.assertRaises(ValueError):
                validate_nodes(x)
        for n,eps in [(3,.1),(8,1.),(1,0.),(513,0.)]:
            with self.assertRaises(ValueError):
                make_mesh(n, epsilon=eps)
        for speed,weight in [(0.,.5),(1.,1.1),(1.,float("nan"))]:
            with self.assertRaises(ValueError):
                solve(make_mesh(4), speed, weight)

    def test_cli_roundtrip_and_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            path = base / "first"
            def run(*args):
                return subprocess.run([sys.executable, str(HERE/"lab.py"), "spectrum", *map(str,args)],
                                      capture_output=True)
            args = ["--elements", "8", "--epsilon", ".25", "--speed","8", "--modes","1,5"]
            self.assertEqual(run(*args,"--out",path).returncode, 0)
            saved = (path/"spectrum.csv").read_bytes()
            self.assertNotEqual(run(*args,"--out",path).returncode, 0)
            self.assertEqual(saved, (path/"spectrum.csv").read_bytes())
            self.assertNotEqual(run(*args,"--modes","8","--out",base/"bad").returncode,0)
            self.assertFalse((base/"bad").exists())
            replay = base/"replay"
            self.assertEqual(run("--nodes",path/"nodes.json","--speed","8","--modes","1,5","--out",replay).returncode,0)
            def freqs(p):
                with (p/"spectrum.csv").open() as f:
                    return [float(row["fem_Hz"]) for row in csv.DictReader(f)]
            assert_allclose(freqs(path), freqs(replay))
            with np.load(path/"matrices.npz") as f:
                self.assertEqual(f["K_unit"].shape,(7,7))
                self.assertEqual(float(f["speed_m_s"]),8.)


if __name__ == "__main__":
    unittest.main(verbosity=2)
