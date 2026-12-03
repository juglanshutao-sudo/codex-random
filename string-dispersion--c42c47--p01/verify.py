"""Reproducible checks independent of saved reports. Python standard unittest."""
import csv
import json
from boundary import grid, periodic_ratios, reference_lambda, select_grid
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

    def test_extreme_length_units_preserve_the_spectrum(self):
        for weight in (0., .5, 1.):
            expected = solve(make_mesh(4), 1., weight)
            for factor in (1e-300, 1e-162, 1e162, 1e300):
                nodes = make_mesh(4, factor)
                for matrices in (None, assemble(nodes)):
                    actual = solve(nodes, factor, weight, matrices)
                    assert_allclose(actual.fe, expected.fe, rtol=3e-14)
                    assert_allclose(actual.error, expected.error, atol=7e-15)
                    self.assertLess(max(actual.residual), 1e-13)

    def test_representable_high_frequencies(self):
        for length, speed, n, fundamental in [(1e-306, 70., 4, 3.5e307), (1e-307, 20., 2, 1e308)]:
            x = make_mesh(n, length)
            for weight in (0., .5, 1.):
                computed = solve(x, speed, weight, assemble(x))
                multiples = np.arange(1, n)
                assert_allclose(computed.exact/fundamental, multiples, rtol=2e-15)
                assert_allclose(computed.fe/fundamental,
                                multiples * symbol_ratio(multiples*np.pi/n, weight), rtol=3e-15)

    def test_very_high_modes_are_checked_individually(self):
        x = make_mesh(4)
        for speed,length in [(1.1e308, 1.), (1.e308, .375)]:
            n = 4 if length == 1. else 2
            spec = solve(make_mesh(n,length),speed,0.)
            assert_allclose(spec.exact[-1]/speed, (n-1)/(2*length), rtol=2e-15)
        single = solve(x, 1.7e308, .5, modes=[1])
        self.assertTrue(np.isfinite(single.fe[0]))
        with self.assertRaises(ValueError):
            solve(x, 1.7e308, .5)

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

    def test_ill_conditioned_cli_never_publishes_frequencies(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for exponent in (48, 52):
                x = [0.,.25,.5,.5+2.**-exponent,.75,1.]
                (base/"nodes.json").write_text(json.dumps(x))
                proc = subprocess.run([sys.executable, str(HERE/"lab.py"), "spectrum",
                    "--nodes", str(base/"nodes.json"), "--weights","0", "--modes","1",
                    "--out",str(base/"unsafe")], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("conditioning indicator",proc.stderr)
                self.assertFalse((base/"unsafe").exists())

    def test_smooth_family_and_independent_crossing(self):
        for amp, sizes in ((.6, (48,96)), (.095*2*np.pi,(64,128))):
            errors = []
            for n in sizes:
                x = grid(n,"smooth",amp)
                s = solve(x,1.,.5)
                np.testing.assert_allclose(x[::2],grid(n//2,"smooth",amp))
                ref = np.sqrt(reference_lambda(x,.5,2))/(2*np.pi)
                self.assertAlmostEqual(ref/s.fe[1],1.,delta=1e-10)
                errors.append(s.error[1])
            self.assertGreater(errors[-1],0)
            self.assertAlmostEqual(np.log2(errors[0]/errors[1]),2.,delta=.05)

    def test_periodic_branches_and_finite_center_mode(self):
        for n in (2,12,96):
            for eps in (0.,-.5,.5):
                for a in (0.,.5,1.):
                    s = solve(make_mesh(n,epsilon=eps),1.,a)
                    ref = periodic_ratios(n,eps,a)
                    assert_allclose(s.fe/s.exact,ref,rtol=1e-10)
                    self.assertEqual(len(ref),n-1)

    def test_exhaustive_grid_selection(self):
        args = ("alternating",.5,.5,8)
        trials, modes = select_grid(*args,96,1.)
        self.assertEqual([r["elements"] for r in trials],list(range(10,29,2)))
        self.assertEqual(trials[-1]["verdict"],"pass")
        self.assertTrue(all(r["verdict"]=="fail" for r in trials[:-1]))
        self.assertEqual(len(modes),8)
        self.assertLess(max(abs(r["signed_error_pct"]) for r in modes),1.)
        capped, modes = select_grid(*args,26,1.)
        self.assertEqual(capped[-1]["verdict"],"fail")
        self.assertFalse(modes)
        tie,_ = select_grid(*args,96,trials[0]["max_abs_error_pct"])
        self.assertEqual(tie[-1]["verdict"],"indeterminate")
        self.assertEqual(select_grid("alternating",.5,.5,8,9,1.),([],[]))
        with self.assertRaises(ValueError):
            select_grid("alternating",np.nan,.5,8,9,1.)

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
