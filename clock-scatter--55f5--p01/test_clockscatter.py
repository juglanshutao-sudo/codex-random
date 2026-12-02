import csv
import io
import math
import random
import unittest
from itertools import accumulate

import clockscatter as cs


class EstimatorTests(unittest.TestCase):
    def test_hand_computed_both_grids_and_final_start(self):
        for method, expected, pairs in [("overlap",70.875,3), ("aligned",86.0625,2)]:
            result = cs.estimate([1,2,4,8,16,32], 2, method)
            self.assertEqual((result.avar, result.valid), (expected,pairs))

    def test_gap_preserves_alignment(self):
        for method, expected, pairs in [("overlap",101.25,2), ("aligned",162,1)]:
            result = cs.estimate([None,2,4,8,16,32], 2, method)
            self.assertEqual((result.avar, result.valid), (expected,pairs))

    def test_phase_oracle(self):
        rng = random.Random(2)
        for n in (7, 16, 41):
            data = [rng.randint(-200,200) for _ in range(n)]
            phase = [0,*accumulate(data)]
            for m in range(1,n//2+1):
                for method,stride in (("aligned",m),("overlap",1)):
                    terms = [(phase[i+2*m]-2*phase[i+m]+phase[i])**2
                             for i in range(0,n-2*m+1,stride)]
                    expected = sum(terms)/(2*m*m*len(terms))
                    self.assertAlmostEqual(cs.estimate(data,m,method).avar, expected)

    def test_linear_drift_and_single_term(self):
        for m in (1,4,8):
            self.assertEqual(cs.estimate(range(16), m).avar, m*m/2)
        self.assertEqual(cs.estimate([3,3],1).avar,0)

    def test_missing_or_short(self):
        for data in ([],[1],[1,None],[None,None]):
            result = cs.estimate(data,1)
            self.assertIsNone(result.avar)
            self.assertEqual(result.valid,0)

    def test_bad_inputs(self):
        for data,m,method in (([1,2],0,"overlap"),([1,2],1.5,"overlap"),
                              ([1,math.inf],1,"overlap"),([1,2],1,"wrong")):
            with self.assertRaises(ValueError):
                cs.estimate(data,m,method)

    def test_read_trace(self):
        self.assertEqual(cs.read_trace(io.StringIO("index,y\n0,0\n1,NA\n2,\n3,-1.2\n")),
                         [0.0,None,None,-1.2])
        for source in ("index,y\n1,0\n","y\n0\n","index,y\n0,NaN\n","index,y\n0,4,3\n"):
            with self.assertRaises(ValueError):
                cs.read_trace(io.StringIO(source))
