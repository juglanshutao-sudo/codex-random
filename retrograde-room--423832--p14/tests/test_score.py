import unittest
from fractions import Fraction as Q
from room_score import compile_score, ScoreError

TEXT = """title Test in fifths
tempo 90
meter 6/8
motif D4:1/3 R:1/5 A4:2/7
voice Lead
voice Echo order=reverse delay=1/11 scale=3/2 transpose=-12 instrument=glass
"""

class ScoreTests(unittest.TestCase):
    def test_reverse_preserves_rest_duration_and_identity(self):
        s = compile_score(TEXT)
        echo = s.parts[1]
        self.assertEqual([e.source for e in echo.events], [3, 2, 1])
        self.assertEqual([e.pitch for e in echo.events], [57, None, 50])
        self.assertEqual(echo.events[0].start, Q(1, 11))
        self.assertEqual(echo.events[1].end - echo.events[1].start, Q(3, 10))
        for part in s.parts:
            for event in part.events:
                self.assertEqual((event.end * s.ppq).denominator, 1)

    def test_rejects_unrepresentable_clock(self):
        with self.assertRaisesRegex(ScoreError, "32767"):
            compile_score(TEXT.replace("1/3 R:1/5 A4:2/7", "1/181 R:1/193"))

    def test_bad_inputs_explain_the_line(self):
        for find, replacement in [('tempo 90', 'tempo x'), ('1/3', '1/0'), ('6/8','3/5'),
                                  ('D4:','C10:'), ('scale=', 'scalee='), ('voice Lead','voice Echo')]:
            with self.subTest(replacement=replacement):
                with self.assertRaisesRegex(ScoreError, r'line \d+'):
                    compile_score(TEXT.replace(find, replacement))

    def test_range_after_transposition(self):
        with self.assertRaisesRegex(ScoreError, 'pitch'):
            compile_score(TEXT.replace('-12', '120'))

    def test_voice_cannot_shadow_report_fields(self):
        with self.assertRaisesRegex(ScoreError, 'reserved'):
            compile_score(TEXT.replace('voice Lead', 'voice start_q'))
