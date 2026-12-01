import unittest
from splice import Code, channel, trace
from oracle import oracle_delay


class Cases(unittest.TestCase):
    def test_survey_example(self):
        book = Code(dict(A="1", B="011", C="010", D="001", E="000"))
        for d, boundary, lag in [(0, 3, 2), (1, 9, 7), (3, 9, 5)]:
            row = trace(book, list("BCDAEB"), d, 16)
            self.assertEqual((row["true_hit"], row["delay"]), (boundary, lag))
            self.assertEqual(row["damaged_hit"], boundary - 1)
            self.assertEqual(oracle_delay(book.words, "BCDAEB", d, 16), lag)

    def test_fixed_width_never_realigns(self):
        b = Code(dict(A="00", B="01", C="10", D="11"))
        t = trace(b, list("ABCDABCD"), 1, 12)
        self.assertIsNone(t["delay"])
        self.assertEqual(t["censor"], "horizon")
        self.assertEqual(t["available_followup"], 12)
        self.assertTrue(t["unfinished_suffix"])

    def test_time_zero_and_cutoff(self):
        b = Code(dict(A="0", B="10", C="11"))
        self.assertEqual(trace(b, ["A"], 0, 0)["delay"], 0)
        self.assertEqual(trace(b, ["B"], 1, 9)["censor"], "eof")
        b = Code(dict(A="1", B="011", C="010", D="001", E="000"))
        self.assertIsNone(trace(b, list("BCDAEB"), 0, 1)["delay"])
        self.assertEqual(trace(b, list("BCDAEB"), 0, 2)["delay"], 2)

    def test_invalid(self):
        for words in [dict(A="1"),dict(A="0", B="01"),dict(A="0", B="0"),dict(A="0", B="11")]:
            with self.assertRaises(ValueError):
                Code(words)
        book = Code(dict(A="0", B="1"))
        for args in [([], 0, 1), (["?"], 0, 1), (["A"], -1, 1),
                     (["A"], True, 1), (["A"], 1, 0), (["A"], 0, -1)]:
            with self.assertRaises(ValueError):
                trace(book, *args)
        with self.assertRaises(ValueError):
            channel({"weights": {"A": 1, "B": 2, "C": 1, "D": 2},
                     "books": {"x": dict(A="00", B="01", C="10", D="11"),
                               "y": dict(A="00", C="01", B="10", D="11")}})


class LawTests(unittest.TestCase):
    def test_enumerated_weighted_paths(self):
        from fractions import Fraction
        from itertools import product
        from math import prod
        from law import exact_survival
        weights = dict(A=6, B=3, C=2, D=1)
        horizon = 4
        for words in [dict(A="0", B="10", C="110", D="111"),
                      dict(A="0", B="11", C="100", D="101")]:
            unresolved = [0] * (horizon + 1)
            total = 0
            # Four following symbols always provide at least four surviving bits.
            for original, word in words.items():
                for d in range(len(word)):
                    for follow in product(weights, repeat=horizon):
                        mass = weights[original] * prod(weights[s] for s in follow)
                        lag = oracle_delay(words, (original,) + follow, d, horizon)
                        total += mass
                        for t in range(horizon + 1):
                            if lag is None or lag > t:
                                unresolved[t] += mass
            self.assertEqual(exact_survival(words, weights, horizon),
                             [Fraction(count, total) for count in unresolved])

    def test_fixed_width_law(self):
        from law import exact_survival
        words = dict(A="00", B="01", C="10", D="11")
        self.assertEqual(exact_survival(words, dict.fromkeys(words, 1), 15), [1] * 16)
        words = dict(A="1", B="0")
        self.assertEqual(exact_survival(words, dict.fromkeys(words, 1), 0), [0])
