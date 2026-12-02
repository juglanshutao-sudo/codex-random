import unittest
from notation import BELLS, apply, compile_lead, permutation


class Rules(unittest.TestCase):
    def test_plain_bob_minor_reference(self):
        changes = compile_lead("&x16x16x16,12", 6)
        rows = ["123456"]
        for _ in range(5):
            for mark, moves in changes:
                rows.append(apply(rows[-1], moves))
        self.assertEqual(rows[12], "135264")
        self.assertEqual(rows[::12], ["123456","135264","156342","164523","142635","123456"])
        self.assertEqual(len(rows), 61)
        self.assertEqual(len(set(rows[:-1])), 60)

    def test_external_places_and_internal_gap(self):
        self.assertEqual(permutation("4", 6), permutation("14", 6))
        self.assertEqual(permutation("3", 6), permutation("36", 6))
        self.assertEqual(permutation("4", 5), permutation("145", 5))
        self.assertEqual(permutation("0", 10), permutation("10", 10))
        for mark in ("13", "31", "11", "7"):
            with self.subTest(mark=mark), self.assertRaises(ValueError):
                permutation(mark, 6)
        with self.assertRaises(ValueError):
            permutation("x", 5)

    def test_all_legal_explicit_patterns(self):
        for stage in range(3, 13):
            rounds = BELLS[:stage]
            for mask in range(1 << stage):
                mark = "".join(c for i,c in enumerate(rounds) if mask & (1<<i)) or "x"
                try:
                    moves = permutation(mark, stage)
                except ValueError:
                    continue
                self.assertEqual(sorted(moves), list(range(stage)))
                self.assertTrue(all(abs(i-j) <= 1 for i,j in enumerate(moves)))
                self.assertEqual(apply(apply(rounds, moves), moves), rounds)

    def test_full_equivalence_and_malformed(self):
        self.assertEqual(compile_lead("-16-16-16,12", 6), compile_lead("x16x16x16x16x16x12", 6))
        for pn in (".12", "16..12", "x16.", "&x16", "x16,,12", "x16,12.x", "x(14)"):
            with self.subTest(pn=pn), self.assertRaises(ValueError):
                compile_lead(pn, 6)
