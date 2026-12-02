from collections import Counter
from itertools import permutations
import unittest
from cofactor import Formula, analyze, diagram


class PrefixTests(unittest.TestCase):
    def test_fixed_prefix_and_independent_permutation_counts(self):
        expr = "(a & (b ^ d)) | (~a & (c ^ e))"
        f = Formula(expr)
        truth = f.truth(f.names)
        for prefix in ([], ["d"], ["d", "a"], f.names):
            report = analyze(dict(expression=expr, prefix=prefix))
            expected = Counter()
            for suffix in permutations(v for v in f.names if v not in prefix):
                candidate = diagram(f.names, truth, [*prefix, *suffix])
                expected[candidate["size"], candidate["peak"]] += 1
            self.assertEqual(expected, {(r["size"], r["peak"]): r["orders"]
                                         for r in report["joint_spectrum"]})
        for prefix in (["a", "a"], ["unknown"], "a"):
            with self.assertRaises(ValueError):
                analyze(dict(expression=expr, prefix=prefix))

    def test_public_tokens(self):
        self.assertEqual(analyze({"expression": "in ^ ~while"})["variables"], ["in", "while"])
        for expression in ("0x_0", "0b1", "0_0", "00", "2", "a b"):
            with self.assertRaises(ValueError):
                analyze(dict(expression=expression))
