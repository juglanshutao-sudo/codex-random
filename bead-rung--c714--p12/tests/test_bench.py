import itertools
import unittest
from bench import audit, removable, transcript
from pattern import PatternError
from test_pattern import tiny


class BenchTests(unittest.TestCase):
    def test_all_removal_candidates_against_brute_force(self):
        for n in range(1, 6):
            for a in itertools.product("AB", repeat=n):
                longer = "".join(a)
                for b in itertools.product("AB", repeat=n-1):
                    shorter = "".join(b)
                    actual = removable(longer, shorter)
                    found = [] if actual is None else list(range(actual[0], actual[1]+1))
                    expect = [k for k in range(n) if longer[:k]+longer[k+1:] == shorter]
                    self.assertEqual(found, expect)

    def test_every_chart_cell_in_fixed_reverse_window(self):
        # Needle positions 5..8 of the fixed hand table are G F E H.
        for delta, column in enumerate([3,2,1,4]):
            needle = list("GFEH")
            needle[delta] = "A"
            ok, rows = audit(tiny(), "".join(needle), 5, 8)
            self.assertFalse(ok)
            self.assertIn(f"load {5+delta} (work round 2, chart column {column})", rows[-1])

    def test_difference_shapes(self):
        for observed, message in [("BA", "MATCH"), ("A", "Missing B"), ("B", "Missing A"),
                                  ("BAA", "positions 2-3 equivalent"), ("BAX", "unknown"),
                                  ("BC", "Substitution"), ("AABC", "Multiple")]:
            with self.subTest(observed=observed):
                if message == "unknown":
                    with self.assertRaisesRegex(PatternError, message):
                        audit(tiny(), observed, 11, 12)
                else:
                    ok, rows = audit(tiny(), observed, 11, 12)
                    self.assertEqual(ok, message == "MATCH")
                    self.assertIn(message, " ".join(rows))

    def test_range_transcription_grammar(self):
        self.assertEqual(transcript("A B*3 # label", {"A": 1, "B": 1}), "ABBB")
        for bad in ("A*0", "A*90000", "A2", "a", "AB*3"):
            with self.assertRaises(PatternError):
                transcript(bad, {"A":1,"B":1})
        with self.assertRaises(PatternError):
            audit(tiny(), "A", 0, 2)
