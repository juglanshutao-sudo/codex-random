import importlib.util
import unittest


class LiftRuleTest(unittest.TestCase):
    def test_unique_split_and_dead_against_substitution(self):
        self.assertTrue(importlib.util.find_spec("engine"), "缺少局部分支计算器")
        from engine import lift_rule
        fixtures = [
            ([-7, 0, 1], 3, 1, 1, "unique", 1, 2, [4]),
            ([0, 0, 1], 2, 2, 0, "all", 0, 0, [0, 4]),
            ([0, 0, 1], 2, 2, 2, "dead", 1, 0, []),
        ]
        for coeff, p, level, root, kind, q, d, expected in fixtures:
            m = p**level
            witness, children = lift_rule(coeff, p, level, root)
            direct = [r for r in range(root, p*m, m)
                      if sum(a*r**i for i, a in enumerate(coeff)) % (p*m) == 0]
            self.assertEqual(expected, direct)
            self.assertEqual(list(children), direct)
            self.assertEqual((witness["kind"], witness["q"], witness["d"]), (kind, q, d))
