import csv
import math
from pathlib import Path
import unittest

from model import Camera, information_bounds, theory
from test_experiment import verify_archive


def product(left, right):
    return [[sum(a*b for a,b in zip(row,col)) for col in zip(*right)] for row in left]


def inverse(a):
    n = len(a)
    aug = [row[:] + [float(i == j) for j in range(n)] for i,row in enumerate(a)]
    for i in range(n):
        # Positive definite so no pivot exchange needed for these small systems.
        aug[i] = [v/aug[i][i] for v in aug[i]]
        for k in range(n):
            if k != i:
                aug[k] = [v-aug[k][i]*w for v,w in zip(aug[k],aug[i])]
    return [row[n:] for row in aug]


def trace_product(a,b):
    return sum(x*y for row,col in zip(a,zip(*b)) for x,y in zip(row,col))


class PrecisionTests(unittest.TestCase):
    def test_dense_fisher(self):
        for n in (2,4,8):
            for tau in (0.,.3,1.):
                d, noise = .8,.36
                cam = Camera(d,1,tau,math.sqrt(noise),n+1)
                def derivative(diagonal,adjacent):
                    return [[diagonal if i == j else adjacent if abs(i-j)==1 else 0.
                             for j in range(n)] for i in range(n)]
                g = derivative(2-2*tau/3,tau/3)
                h = derivative(2.,-1.)
                kinv = inverse([[d*g[i][j]+noise*h[i][j] for j in range(n)] for i in range(n)])
                kg, kh = product(kinv,g),product(kinv,h)
                gg,gh,hh = (trace_product(x,y)/2 for x,y in [(kg,kg),(kg,kh),(kh,kh)])
                fixed, joint = information_bounds(cam)
                self.assertAlmostEqual(fixed,1/math.sqrt(gg))
                self.assertAlmostEqual(joint,math.sqrt(hh/(gg*hh-gh*gh)))
                self.assertGreaterEqual(theory(cam)["cve_rmse_exact"]+1e-12,joint)

    def test_boundaries(self):
        self.assertEqual(information_bounds(Camera(0,1,.7,.4,5)),(None,None))
        fixed,joint = information_bounds(Camera(.4,1,.7,0,5))
        self.assertIsNone(joint)
        self.assertAlmostEqual(fixed, .4*math.sqrt(2/4))

    def test_archived_full_exposure(self):
        folder = Path("evidence/v3/full-exposure")
        self.assertEqual(verify_archive(folder), (7,7168))
        with (folder/"precision.csv").open() as f:
            rows = {r["case"]:r for r in csv.DictReader(f)}
        self.assertEqual(rows["full-right-short"]["mc_lower_mse_95"],"unresolved")
        self.assertEqual(rows["full-right-long"]["mc_lower_mse_95"],"cve")
        self.assertEqual(rows["near-crossing"]["exact_lower_mse"],"one")
        self.assertEqual(rows["near-crossing"]["mc_lower_mse_95"],"cve")
