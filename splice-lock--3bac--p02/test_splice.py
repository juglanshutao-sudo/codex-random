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
