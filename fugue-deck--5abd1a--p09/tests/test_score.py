import unittest
from fugue import compile_score, ScoreError

SCORE = """title Silver Reed
tempo 120
meter 3/4
motif turn C4:1/3 R:2/3 E4:2 G4:1/2
voice Alto program=40 velocity=76
place Alto turn at 1/2 reverse invert=C4 shift=12 stretch=3/2
"""

class TransformTests(unittest.TestCase):
    def test_asymmetric_retrograde_of_time_and_pitch(self):
        score = compile_score(SCORE)
        notes = score["voices"][0]["notes"]
        self.assertEqual([(n["pitch"], n["on"], n["off"], n["token"]) for n in notes],
                         [(65,240,600,4),(68,600,2040,3),(72,2520,2760,1)])

    def test_reject_overlap_between_entries(self):
        with self.assertRaisesRegex(ScoreError, "overlap"):
            compile_score(SCORE + "place Alto turn at 1\n")

    def test_reject_inexact_grid(self):
        with self.assertRaisesRegex(ScoreError, "grid"):
            compile_score(SCORE.replace("at 1/2", "at 1/7"))
