from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest

from score import parse_pitch, read_score
from solver import Weights, ranked

HERE = Path(__file__).resolve().parent


def brute(pitches, tuning, frets, span, weights):
    # Generate via physical (position, string, fret) rather than pitch subtraction.
    layers = [[(s, f, p) for p in range(1, max(1, frets)+1)
               for s in range(1, len(tuning)+1) for f in range(frets+1)
               if (not f or p <= f < p + span) and tuning[-s] + f == pitch]
              for pitch in pitches]
    scores = {}
    for path in product(*layers):
        shift = sum(abs(a[2]-b[2]) for a,b in zip(path, path[1:]))
        cross = sum(abs(a[0]-b[0]) for a,b in zip(path, path[1:]))
        reach = sum(max(0, fret-pos-1) for _, fret, pos in path)
        cost = weights[0]*shift + weights[1]*cross + weights[2]*reach
        strings = tuple(s for s, _, _ in path)
        scores[strings] = min(scores.get(strings, cost), cost)
    return scores


class NeckTests(unittest.TestCase):
    def test_exhaustive_ranked(self):
        for tuning in ((60, 62), (62, 60), (60, 60)):
            for pitches in product(range(60, 64), repeat=3):
                for span, weights in ((1, Weights()), (3, Weights(1, 3, 2)), (2, Weights(0, 0, 0))):
                    truth = brute(pitches, tuning, 3, span, weights)
                    routes = ranked(pitches, tuning, 3, span, weights, 3)
                    self.assertEqual([c for c, _ in routes], sorted(truth.values())[:3])
                    keys = [tuple(s.string for s in path) for _, path in routes]
                    self.assertEqual(len(keys), len(set(keys)))
                    for (cost, path), key in zip(routes, keys):
                        self.assertEqual(cost, truth[key])
                        for pitch, state in zip(pitches, path):
                            self.assertEqual(tuning[-state.string] + state.fret, pitch)
                            self.assertTrue(state.fret == 0 or state.position <= state.fret < state.position + span)

    def test_notes_rests_bars(self):
        notes = read_score("| C4:1/2 R:3/2 | B#3 Db4 |", -12)
        self.assertEqual([(e.pitch, e.bar) for e in notes], [(48,1),(None,1),(48,2),(49,2)])
        self.assertEqual(notes[0].beats, Fraction(1,2))
        self.assertEqual(parse_pitch("C♭4"), 59)
        for bad in ("", "R:2", "C4:0", "C4:-2", "C4:3/0", "H4", "[C4,E4]", "C4:"):
            with self.assertRaises(ValueError, msg=bad):
                read_score(bad)

    def test_preserve_intent_at_barlines(self):
        self.assertEqual([e.bar for e in read_score("| C4 | R:4 | D4 |")], [1, 2, 3])
        for bad in ("C4 | | D4", "| | C4", "D4 ||", "C4 |\n; comment\n | D4"):
            with self.assertRaisesRegex(ValueError, "line .*timed rest"):
                read_score(bad)

    def test_cli_score_roundtrip(self):
        result = subprocess.run([sys.executable, "-B", str(HERE/"fretwalk.py"), str(HERE/"examples/frere-jacques.mel"),
                                 "--format", "json"], capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        self.assertEqual(len(data["routes"]), 3)
        for route in data["routes"]:
            self.assertEqual(len(route["events"]), 32)
            self.assertEqual(sum(Fraction(e["beats"]) for e in route["events"]), 32)
            self.assertEqual(route["cost"], sum(route["units"][k]*w for k,w in data["weights"].items()))

    def test_cli_impossible(self):
        args = [sys.executable, "-B", str(HERE/"fretwalk.py"), "-", "--frets", "0"]
        result = subprocess.run(args, input="E4 | R Bb4", text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)
        self.assertIn("bar 2, event 3: Bb4", result.stderr)


if __name__ == "__main__":
    unittest.main()
