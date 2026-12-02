import csv
import math
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

from model import SQRT_PI, Similarity, erfcx, half_front, simulate


class ReferenceTests(unittest.TestCase):
    def test_sharp_benchmark_against_tabulated_lambda(self):
        ref = Similarity.solve(1., 0.)
        self.assertAlmostEqual(ref.b, .6200626333136, places=12)
        self.assertEqual(ref.state(0, .1), (1., 1.))
        self.assertEqual(ref.state(.8, .1), (0., 0.))

    def test_analytic_continuity_and_heat_flux_match(self):
        for ste in (.2, 1., 3.):
            for w in (.0125, .05, .2):
                ref = Similarity.solve(ste, w)
                x = 2*ref.b  # t=1
                h = 1.e-7
                center, f = ref.state(x, 1)
                left, _ = ref.state(x-h, 1)
                right, _ = ref.state(x+h, 1)
                self.assertAlmostEqual(center, w, places=12)
                self.assertAlmostEqual(f, 1., places=12)
                self.assertLess(abs((left-center)/h-(center-right)/h), .0001)

    def test_integrated_energy_and_volume_by_independent_midpoint_quadrature(self):
        t, n = .09, 20000
        for w in (.02, .2):
            ref = Similarity.solve(.7, w)
            dx = 1.5/n
            states = [ref.state((i+.5)*dx, t) for i in range(n)]
            volume, half = ref.fronts(t)
            self.assertAlmostEqual(volume, math.fsum(f for _, f in states)*dx, places=6)
            self.assertAlmostEqual(ref.state(half, t)[1], .5, places=12)
            energy = math.fsum(T+f/.7 for T, f in states)*dx
            self.assertAlmostEqual(energy, ref.wall_energy(t), places=6)

    def test_scaled_tail(self):
        self.assertAlmostEqual(erfcx(25), .02254957243264136, places=15)
        near_sharp = Similarity.solve(.2, 1.e-7)
        sharp = Similarity.solve(.2, 0)
        for x in near_sharp.fronts(.05):
            self.assertLess(abs(x-sharp.fronts(.05)[0]), 1e-7)


class FiniteVolumeTests(unittest.TestCase):
    def test_one_step_boundary_energy_and_melt(self):
        row, temp, f, h = simulate(1, 0, 4, 1, .25, [.01])[0]
        self.assertEqual(row["steps"], 1)
        self.assertAlmostEqual(h[0], .32)
        self.assertEqual(h[1:], [0]*3)
        self.assertEqual(temp, [0]*4)
        self.assertAlmostEqual(f[0], .32)
        self.assertAlmostEqual(row["wall_input"], .08)
        self.assertAlmostEqual(row["balance_residual"], 0)

    def test_profile_bounds_order_and_closure(self):
        for w in (0, .05, .2):
            row, T, f, H = simulate(1, w, 48, 1., 1/3, [.05])[0]
            for field in (T, f, H):
                self.assertTrue(all(a >= b >= 0 for a,b in zip(field, field[1:])))
            self.assertLessEqual(max(T+f), 1.)
            self.assertLess(max(abs(h-t-p) for h,t,p in zip(H,T,f)), 5e-15)
            self.assertLess(abs(row["balance_residual"]), 1.e-13)
            for metric in ("volume", "half"):
                self.assertAlmostEqual(row[metric+"_total_error"],
                                       row[metric+"_grid_error"]+row[metric+"_model_bias"])

    def test_far_wall_and_invalid_input(self):
        for kwargs in (dict(times=[.02,.01]), dict(fourier=.34), dict(width=-.1),
                       dict(times=[float("nan")]), dict(ste=0), dict(length=.001)):
            params = dict(ste=1,width=.1,n=16,length=1.,fourier=.25,times=[.01])
            params.update(kwargs)
            with self.assertRaises(ValueError):
                simulate(**params)
        with self.assertRaisesRegex(ValueError, "extend"):
            half_front([1., .9, .7], .1)

    def test_cli_write_read_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = [sys.executable, str(Path(__file__).with_name("bench.py")), "case", "--out", tmp]
            subprocess.run(args, check=True, capture_output=True)
            with (Path(tmp)/"profiles.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 192)
            fail = subprocess.run([*args, "--width", "-.02"], capture_output=True)
            self.assertEqual(fail.returncode, 2)
            self.assertIn(b"width", fail.stderr)


if __name__ == "__main__":
    unittest.main()
