import unittest

import numpy as np

from audit_conditional import integer_oracle
from conditional import enumerate_fixed, transformed
from experiment import design


class ConditionalTests(unittest.TestCase):
    def test_all_tied_outcomes(self):
        y = np.ones((8,2))
        delta, ct, pt = enumerate_fixed(y,design(8),design(16))
        self.assertTrue(np.all(delta == 0) and np.all(ct == 70) and np.all(pt == 12870))

    def test_discrete_all_signs_against_integer_oracle(self):
        y = np.arange(-4,12,dtype=float).reshape(8,2)/4
        for form in ("continuous","rounded","binary"):
            values = transformed(y,form)
            obs, ct, pt = enumerate_fixed(values,design(8),design(16))
            oracle = integer_oracle(values.ravel())
            self.assertEqual(list(zip(obs,ct,pt)),oracle)

    def test_frozen_review_counterexamples(self):
        c,p = design(8),design(16)
        with np.load("evidence/v1/outcomes.npz") as raw:
            pairs = raw["y"][raw["rhos"].tolist().index(0)][:2]
        for y, expected in zip(pairs, (0,8)):
            _, ct, pt = enumerate_fixed(y,c,p)
            self.assertEqual(np.count_nonzero(ct <= 2),2)
            self.assertEqual(np.count_nonzero(pt*70 <= 2*12870),expected)
