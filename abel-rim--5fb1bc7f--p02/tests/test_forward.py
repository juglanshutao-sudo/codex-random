"""Regression for the V1 narrow-shell counterexample, standard-library LOS reference."""
from math import exp, hypot, sqrt
import unittest
import numpy as np
from abel import make_shell, grid


def reference_column(b, center, sigma):
    # Integrate along the ray rather than radial rings. Give the quadrature each
    # interval that intersects a steep transition, including the tangential ray.
    u, w = np.polynomial.legendre.leggauss(24)
    radii = [center+k*sigma for k in range(-12, 13)]
    cuts = [0.] + [sqrt((r-b)*(r+b)) for r in radii if b < r < 1] + [sqrt(1-b*b)]
    total = 0.
    for l, h in zip(cuts, cuts[1:]):
        q = (h-l)*u/2 + (l+h)/2
        total += (h-l)*sum(weight*exp(-.5*((hypot(b,z)-center)/sigma)**2)
                           for weight,z in zip(w,q))
    return total


class AccuracyTests(unittest.TestCase):
    def test_certified_single_and_double(self):
        for n, sep in [(32,0), (64,4)]:
            _, rays = grid(n)
            for width in (.001,.005,.01,.03,.05,.12,.65,1.35):
                with self.subTest(n=n, sep=sep, width=width):
                    shell = make_shell(n, width, sep)
                    ref = np.array([sum(reference_column(b,rays[k],width/n) for k in shell.locations)
                                    for b in rays])
                    error = max(abs(shell.clean-ref))/max(ref)
                    self.assertLessEqual(error, shell.max_error_over_peak_bound+1e-12)
                    self.assertLessEqual(shell.max_error_over_peak_bound, .009)

    def test_outside_domain(self):
        for w in (0,.00099,float('inf'),33):
            with self.assertRaisesRegex(ValueError, 'supported shell width'):
                make_shell(32,w)
