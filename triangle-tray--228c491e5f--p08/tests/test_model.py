from collections import Counter
from fractions import Fraction
import importlib.util
import itertools
import random
import unittest


class Method(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("method"), "serving and inference module missing")
        import method
        self.method = method

    def test_every_allocated_code_identifies_only_one_cup(self):
        for n in (1, 5, 6, 13, 24, 299, 300):
            for seed in range(10):
                trays = self.method.assign(n, random.Random(seed))
                self.assertEqual(len(trays), n)
                counts = Counter(order for order, _ in trays)
                six = ["AAB","ABA","ABB","BAA","BAB","BBA"]
                self.assertLessEqual(max(counts[o] for o in six)-min(counts[o] for o in six), 1)
                codes = [code for order, row in trays for code in row]
                self.assertEqual(len(set(codes)), 3*n)
                self.assertTrue(all(len(c)==3 and c.isascii() and c.isdigit() for c in codes))

    def test_independent_enumeration_of_guessing(self):
        for n in range(1, 8):
            outcomes = Counter(sum(c==0 for c in v) for v in itertools.product(range(3), repeat=n))
            for k in range(n+1):
                self.assertEqual(self.method.tail(n,k), Fraction(sum(q for s,q in outcomes.items() if s>=k), 3**n))
        self.assertEqual(self.method.tail(12,7), Fraction(11771,177147))
        self.assertEqual(self.method.tail(12,8), Fraction(3323,177147))
        self.assertEqual(self.method.threshold(12,Fraction(1,20)), 8)
        self.assertIsNone(self.method.threshold(2,Fraction(1,20)))
        self.assertEqual(self.method.threshold(5,Fraction(11,243)),4)

    def test_reject_invalid_statistical_inputs(self):
        for n,k in [(0,0),(-1,0),(4,5),(4,-1)]:
            with self.assertRaises(ValueError): self.method.tail(n,k)
        for n in (0,301):
            with self.assertRaises(ValueError): self.method.assign(n,random.Random(1))


if __name__=='__main__': unittest.main()
