import csv
import io
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

import arc_design as ad


class Geometry(unittest.TestCase):
    def test_exact_circle_both_plans(self):
        for plan in ad.PLANS:
            points = ad.acquire(plan, 30, 32, 0, "ideal", 1, 0)[-1]
            result = ad.fit_circle(points)
            self.assertEqual(result.status, "ok")
            np.testing.assert_allclose([result.x,result.y,result.radius], [3,-2,10], atol=1e-10)
            self.assertLess(result.rms, 1e-12)

    def test_collinear_duplicate_invalid(self):
        for points in ([[1,2],[1,2],[1,2]], [[0,0],[1,1],[2,2]]):
            self.assertEqual(ad.fit_circle(points).status, "rank_deficient")
        for points in ([1,2], [[1,2],[3,4]], [[1,2],[3,4],[1,np.nan]]):
            with self.assertRaises(ValueError):
                ad.fit_circle(points)

    def test_independent_unprofiled_solver(self):
        points = ad.acquire("three", 60, 32, .005, "site", 91, 7)[-1]
        oracle = least_squares(lambda v: np.linalg.norm(points-v[:2],axis=1)-v[2],
                               [0,0,12], jac="3-point", ftol=1e-14, xtol=1e-14, gtol=1e-14)
        fit = ad.fit_circle(points)
        np.testing.assert_allclose([fit.x,fit.y,fit.radius], oracle.x, atol=3e-7)
        np.testing.assert_allclose(fit.rms, np.sqrt(np.mean(oracle.fun**2)), rtol=1e-10)

    def test_translation_and_scale(self):
        points = ad.acquire("uniform", 75, 32, .005, "ideal", 11, 2)[-1]
        base = ad.fit_circle(points)
        scaled = ad.fit_circle(points*31+[1e5,3e4])
        np.testing.assert_allclose([scaled.x,scaled.y], np.array([base.x,base.y])*31+[1e5,3e4])
        self.assertAlmostEqual(scaled.radius, base.radius*31, places=5)

    def test_derivative(self):
        p = np.array([[0.1,0.3],[0.3,-0.2],[-0.8,0.1],[0.3,0.9]])
        for c in ([.25,.3],[3.,1.]):
            c = np.array(c)
            numerical = np.column_stack([(ad.radial_residual(c+d,p)-ad.radial_residual(c-d,p))/2e-6
                                         for d in 1e-6*np.eye(2)])
            np.testing.assert_allclose(ad.radial_jacobian(c,p), numerical, atol=1e-9)


class Acquisition(unittest.TestCase):
    def test_budgets_and_site_effects(self):
        q = [ad.acquire(k,60,32,.005,"site",6,0) for k in ad.PLANS]
        self.assertEqual(len(np.unique(q[0][0])),32)
        np.testing.assert_equal(np.unique(q[1][0],return_counts=True)[1],[8,16,8])
        for data in q:
            self.assertEqual(len(data[-1]),32)
            self.assertAlmostEqual(data[1].min(), -30.)
            self.assertAlmostEqual(data[1].max(), 30.)
            for site in set(data[0]):
                self.assertEqual(len(np.unique(data[3][data[0] == site])),1)
        np.testing.assert_equal(q[0][3][[0,-1]],q[1][3][[0,-1]])
        for idx in (0,-1):
            np.testing.assert_equal(q[0][-1][idx],q[1][-1][idx])

    def test_common_touch_noise_and_placement(self):
        for scenario in ad.SCENARIOS:
            noise = []
            for plan in ad.PLANS:
                a = ad.acquire(plan,60,32,.005,scenario,9,2)
                b = ad.acquire(plan,60,32,0.,scenario,9,2)
                noise.append(a[-1]-b[-1])
                self.assertTrue(np.all(abs(a[2]) <= 30+1e-12))
            np.testing.assert_allclose(*noise, atol=1e-14)

    def test_loss_failure_and_tail(self):
        self.assertEqual(ad.score(ad.Fit("nonconverged")),(None,.25))
        self.assertEqual(ad.score(ad.Fit("ok",radius=25.)),(1.5,.25))
        self.assertEqual(ad.score(ad.Fit("ok",radius=10.)),(0.,0.))

    def test_replay_csv_and_cli_validation(self):
        cmd = [sys.executable,"-B",str(Path(ad.__file__)), "sample","--scenario","site","--trial","7"]
        output = subprocess.check_output(cmd, text=True)
        expected = Path(ad.__file__).with_name("examples")/"site-pair-7.csv"
        self.assertEqual(output, expected.read_text())
        rows = list(csv.DictReader(io.StringIO(output)))
        for plan in ad.PLANS:
            points = np.array([[float(r["x"]),float(r["y"])] for r in rows if r["plan"] == plan])
            np.testing.assert_equal(points, ad.acquire(plan,60,32,.005,"site",271828,7)[-1])
        bad = subprocess.run(cmd+["--span","nan"],capture_output=True)
        self.assertEqual(bad.returncode,2)


if __name__ == "__main__":
    unittest.main()
