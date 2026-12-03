import csv
from fractions import Fraction
import json
from math import exp, isclose
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from experiment import sign_sweep, triangle
from routing import Reach, continuous_segment, route, stationary_point
from v0 import solve


class Physics(unittest.TestCase):
    def test_exact_balance_reference(self):
        for dt in (1, 2, 4, 6, 8):
            reach = Reach(4, .25, dt)
            rows, metrics = route(reach, [0., 1., 0.])
            inlet = out = Fraction(0)
            for i, now in enumerate([1, 0, 0, 0], 1):
                out = solve(inlet, now, out, Fraction(dt), Fraction(4), Fraction(1, 4))
                self.assertAlmostEqual(rows[i].out_m3_s, float(out))
                inlet = now
            self.assertLess(abs(metrics["budget_residual_m3"]), 2e-11)
            self.assertLessEqual(abs(rows[-1].out_m3_s), metrics["tail_cutoff_m3_s"])
            self.assertLessEqual(abs(rows[-1].exact_m3_s), metrics["tail_cutoff_m3_s"])

    def test_impulse_convolution(self):
        rng = Random(481)
        flow = [0.] + [rng.random() for _ in range(23)] + [0.]
        for dt in (.1, .6, 1.4, 3., 7.):
            k, x = 2.5, .3
            reach = Reach(k, x, dt)
            rows, _ = route(reach, flow)
            d = 2*k*(1-x) + dt
            a, _, c = reach.coefficients
            kernel = [a] + [4*k*dt/d**2 * c**lag for lag in range(len(flow))]
            for n in range(len(flow)):
                self.assertAlmostEqual(sum(flow[i]*kernel[n-i] for i in range(n+1)),
                                       rows[n].out_m3_s)

    def test_half_weight_shift(self):
        rows, _ = route(Reach(3., .5, 3.), [0., 3., 1., 5., 0.])
        self.assertEqual([p.out_m3_s for p in rows[:6]], [0., 0., 3., 1., 5., 0.])

    def test_steady_and_linear_reservoir(self):
        reach = Reach(4., .25, 1.)
        a, b, c = reach.coefficients
        self.assertAlmostEqual(7 * a + 7 * b + 7 * c, 7)
        self.assertAlmostEqual(continuous_segment(reach, 7, 7, 7, .8), 7)
        reach = Reach(4., 0., 1.)
        self.assertAlmostEqual(continuous_segment(reach, 3., 3., .5, .7),
                               3. - 2.5 * exp(-.7 / 4))
        self.assertEqual(reach.storage(9, 3), 4 * 3600 * 3)
        rows, _ = route(Reach(4., 0., 12.), [0., 1., 0.])
        self.assertLess(rows[3].out_m3_s, 0)
        self.assertGreater(rows[3].exact_m3_s, 0)

    def test_independent_ode(self):
        reach = Reach(4., .25, 2.)
        # Integrate the storage differential equation S'=I-O by midpoint RK2 (hours).
        u, v, o = .3, 5., .8
        s = reach.storage(u, o) / 3600
        n = 2000
        h = reach.dt / n
        def rhs(t, storage):
            inlet = u + (v-u)*t/reach.dt
            return inlet - (storage/reach.k-reach.x*inlet)/(1-reach.x)
        for i in range(n):
            s += h*rhs((i+.5)*h, s+.5*h*rhs(i*h, s))
        ref = (s/reach.k-reach.x*v)/(1-reach.x)
        self.assertLess(abs(ref - continuous_segment(reach, u, v, o, reach.dt)), 1e-7)

    def test_extrema_and_sign_boundaries(self):
        self.assertEqual(len(sign_sweep()), 660)
        reach = Reach(4., .25, 4.)
        t, val = stationary_point(reach, 0., 20., 0.)
        self.assertAlmostEqual(t, .86304621735534)
        self.assertLess(val, 0)
        _, m = route(reach, triangle(4))
        self.assertTrue(m["positive_for_every_event"])
        self.assertEqual(m["minimum_m3_s"], 0)
        self.assertLess(m["exact_min_m3_s"], 0)
        self.assertTrue(8 < m["exact_peak_time_h"] < 16)
        self.assertEqual(m["volume_in_m3"], 480 * 3600)

    def test_invalid_and_zero(self):
        for bad in ([1., 0.], [0., float("nan"), 0.], [0., -1., 0.], [0.]):
            with self.assertRaises(ValueError):
                route(Reach(1, 0, 1), bad)
        for k,x,d in [(0,.2,1), (1,.51,1), (2,0,0), (2,float("inf"),1)]:
            with self.assertRaises(ValueError):
                Reach(k,x,d)
        _, m = route(Reach(4, .25, 2), [0., 0., 0.])
        self.assertEqual(m["budget_residual_m3"], 0)
        self.assertIsNone(m["first_negative_step"])


class Command(unittest.TestCase):
    def test_reopen_and_reject(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"in.csv", Path(tmp)/"out.csv"
            src.write_text("time_h,in_m3_s\n0,0\n8,1\n16,0\n")
            cmd = [sys.executable, "-B", "pulse.py", str(src), "--k", "4", "--x", ".25", "--out", str(dst)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["first_negative_step"], 3)
            with dst.open() as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(isclose(float(rows[3]["out_m3_s"]), -32/343))
            previous = dst.read_bytes()
            src.write_text("time_h,in_m3_s\n0,0\n8,1\n17,0\n")
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("等间隔", proc.stderr)
            self.assertEqual(previous, dst.read_bytes())


if __name__ == "__main__":
    unittest.main()
