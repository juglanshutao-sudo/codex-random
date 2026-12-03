import unittest
from fractions import Fraction
from pathlib import Path

from alignment import phase_study
from burst import trace
from report import BAD, FRAME, SYMBOLS


class PhaseTests(unittest.TestCase):
    def test_exact_reweighting_against_individual_traces(self):
        import csv

        root = Path(__file__).parent / "evidence" / "run"
        with (root / "starts.csv").open() as source:
            maps = {int(r["depth"]): r["outcomes_in_start_order"] for r in csv.DictReader(source)
                    if r["width"] == "6"}
        payload = tuple(range(16)) * 2
        direct = []
        for d in (1, 2):
            outcomes = [trace(payload, d, s, 6)["outcome"] for s in range(251)]
            direct.append([SYMBOLS[FRAME.index(o)] in BAD for o in outcomes])
        for masses in (None, [1,0,0,0,0,0,0,0], [0,0,0,1,0,0,0,0], [15,0,0,31,0,0,0,0]):
            rows, weights, a, b = phase_study(maps[1], maps[2], 8, masses)
            for d, risk in enumerate((a, b)):
                expected = sum(Fraction(weights[s%8], sum(weights)*rows[s%8][0]) * bad
                               for s, bad in enumerate(direct[d]))
                self.assertEqual(risk, expected)
            if masses is None:
                self.assertEqual((a, b), (Fraction(93,251), Fraction(176,251)))
            elif masses[0] == 15:
                self.assertEqual(a, b)
        for period, weights in ((0, None), (9, None), (1, [0]), (2, [1]), (2, [-1,2])):
            with self.assertRaises(ValueError):
                phase_study("G"*8, "R"*8, period, weights)


if __name__ == "__main__":
    unittest.main()
