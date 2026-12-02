import csv
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import unittest

from reliability import individual_errors
from time_average import moments


class ReliabilityTests(unittest.TestCase):
    def test_three_step_path_enumeration(self):
        matrix = [[F(3,4), F(1,4)], [F(1,3),F(2,3)]]
        p_zero = expectation = second = F(0)
        for path in product(range(2),repeat=3):
            states = (0,) + path
            chance = F(1)
            for a,b in zip(states,states[1:]):
                chance *= matrix[a][b]
            value = F(sum(path),3)
            expectation += chance*value
            second += chance*value**2
            if sum(path)==0:
                p_zero += chance
        got = moments(matrix,[1.,0.],1,(3,))[3]
        for observed,exact in zip(got,(expectation,second-expectation**2,p_zero)):
            self.assertAlmostEqual(observed,float(exact),14)

    def test_registered_raw_data_and_incomplete_archive(self):
        with (Path(__file__).parent/'evidence/v1/chains.csv').open(newline='') as f:
            raw = list(csv.DictReader(f))
        groups = individual_errors(raw)
        self.assertEqual(len(groups),72)
        relevant = [r for r in groups if (r['graph'],r['m'],r['r'],r['t'])==('doorway',12,1,256)]
        self.assertEqual([r['errors_over_quarter'] for r in relevant],[89,6])
        with self.assertRaises(ValueError):
            individual_errors(raw[:-1])
        with self.assertRaises(ValueError):
            individual_errors(raw + raw[:1])
