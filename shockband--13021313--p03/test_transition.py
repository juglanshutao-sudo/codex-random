"""Separate numerical witnesses for finite-window expectations."""
from math import exp, pi, sqrt
import unittest

from scipy.integrate import quad
from scipy.special import erfc, ndtri
from scipy.stats import beta, binom

from transition import expected


class TestTransition(unittest.TestCase):
    def test_homogeneous_beta_reference(self):
        # Under a single calibration scale F(Q) is Beta(k, w+1-k).
        for w, k, old, now in [(19,18,1,1),(49,45,1,3),(199,180,3,1)]:
            def conditional(p, metric):
                q = old * ndtri((1+p)/2)
                tail = erfc(q/(sqrt(2)*now))
                excess = sqrt(2/pi)*now*exp(-q*q/(2*now*now))-q*tail
                result = [1-tail, 2*q, 2*q + 20*excess]
                return result[metric] * beta.pdf(p,k,w+1-k)
            benchmark = [quad(conditional,0,1,args=(m,),epsabs=2e-10)[0] for m in range(3)]
            analytic = expected(w,w if old==3 else 0,now)
            for value, reference in zip(analytic,benchmark):
                self.assertAlmostEqual(value,reference,places=7)

    def test_mixture_by_conditioning_on_next_error(self):
        # Alternative integral over U=F_target(Y); count scores below Y.
        w,k,high_count=49,45,24
        def prob(u):
            x = 3 * ndtri((1+u)/2)
            p1, p3 = 1-erfc(x/sqrt(2)), u
            return sum(binom.pmf(i, w-high_count, p1) *
                       binom.cdf(k-1-i, high_count, p3) for i in range(w-high_count+1))
        reference = quad(prob,0,1,epsabs=1e-10)[0]
        self.assertAlmostEqual(expected(w,high_count,3)[0],reference,places=8)

    def test_rank_and_source_witnesses(self):
        for w in [19,49,199]:
            for scale in [1,3]:
                self.assertAlmostEqual(expected(w,w if scale==3 else 0,scale)[0],.9,places=9)
        for day, reference in [(0,.423674),(7,.537377),(24,.800686),(47,.895834),
                               (48,.897959),(49,.900000)]:
            self.assertLess(abs(expected(49,day,3)[0]-reference),5.1e-7)

if __name__ == "__main__":
    unittest.main()
