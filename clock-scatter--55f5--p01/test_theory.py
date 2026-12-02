from fractions import Fraction
import itertools
import math
import unittest

from clockscatter import Trace
from theory import gaussian_moments


def brute(values, m, method, model):
    """Dense innovation vectors constructed from individual observations."""
    vectors = []
    step = m if method == "aligned" else 1
    for i in range(0, len(values)-2*m+1, step):
        if None in values[i:i+2*m]:
            continue
        coefficients = [0] * len(values)
        for j in range(i, i+2*m):
            sign = -1 if j < i+m else 1
            indices = (j,) if model == "white" else range(j+1)
            for k in indices:
                coefficients[k] += sign
        vectors.append(coefficients)
    if not vectors:
        return None
    k = len(vectors)
    sum_cov2 = sum(sum(x*y for x,y in zip(a,b))**2 for a,b in itertools.product(vectors,repeat=2))
    mu = Fraction(sum(x*x for x in vectors[0]), 2*m*m)
    variance = Fraction(sum_cov2,2*k*k*m**4)
    return mu,variance,2*mu**2/variance


class TheoryTests(unittest.TestCase):
    def test_direct_covariance_oracle(self):
        for data in ([0]*13, [None,0,0,0,0,0,0,None,0,0,0,0,0,0,0,0], [None]*14):
            for m,method,model in itertools.product((1,2,3,5,8),("aligned","overlap"),("white","walk")):
                with self.subTest(m=m,method=method,model=model,data=data):
                    result = gaussian_moments(Trace(data),m,method,model)
                    expected = brute(data,m,method,model)
                    observed = result.mean, result.estimator_variance, result.effective_df
                    self.assertEqual(observed, expected or (None,)*3)

    def test_efficiency_reversal(self):
        trace = Trace([0]*256)
        for m,model,target in ((8,"white",0.4636212461532358),(64,"walk",1.2310540362612439)):
            over = gaussian_moments(trace,m,"overlap",model)
            aligned = gaussian_moments(trace,m,"aligned",model)
            self.assertAlmostEqual(float(over.estimator_variance/aligned.estimator_variance),target)
            self.assertLess(float(over.effective_df),over.valid)

    def test_single_pair_and_missingness(self):
        for model in ("white","walk"):
            self.assertEqual(gaussian_moments(Trace([1,2]),1,"aligned",model).effective_df,1)
            self.assertIsNone(gaussian_moments(Trace([None,1]),1,"overlap",model).effective_df)
        with self.assertRaises(ValueError):
            gaussian_moments(Trace([0,0]),1,"overlap","pink")
