import unittest
from pathlib import Path
from engine import connection, note_number, parse_score, candidates
from arrange import arrange
from verify_midi import decode


class WorkbookTests(unittest.TestCase):
    def test_parallel_vs_stationary(self):
        a = (48, 55, 64, 72)
        terms = connection(a, (50, 57, 65, 74))
        self.assertIn(("parallel fifth", "Bass/Tenor", 36), terms)
        self.assertIn(("parallel octave", "Bass/Soprano", 36), terms)
        self.assertFalse(any("parallel" in k for k, _, _ in connection(a, a)))

    def test_spelling_and_chord_coverage(self):
        self.assertEqual(note_number("Cb4"), 59)
        self.assertEqual(note_number("B#4"), 72)
        _, events = parse_score("Db/F Ab4 1")
        chord = events[0]
        self.assertTrue(list(candidates(chord)))
        for b, t, a, s in candidates(chord):
            self.assertEqual(b % 12, 5)
            self.assertEqual(s, 68)
            self.assertEqual({p % 12 for p in (b,t,a,s)}, {1,5,8})

    def test_reopen_demo_and_match_source(self):
        midi, report = arrange(Path("examples/arc.score").read_text())
        tempo, parts = decode(midi)
        self.assertEqual(tempo, 714286)
        self.assertEqual([v for v, _ in parts], ["Bass", "Tenor", "Alto", "Soprano"])
        self.assertEqual([p for t,p,d in parts[3][1]], [64,64,69,65,71,67,62,64])
        for _, notes in parts:
            self.assertEqual([t for t,p,d in notes], [0,480,720,1440,1920,2400,2880,3360])
            self.assertEqual([d for t,p,d in notes], [480,240,720,480,480,480,480,960])
        self.assertIn("best phrase cost", report)

    def test_input_errors(self):
        for line in ("C F4 1", "C/Gb E4 1", "C E4 1/7", "tempo 0\nC E4 1"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "line 1"):
                arrange(line)

    def test_conditional_alternate_and_recovery(self):
        score = Path("examples/arc.score").read_text()
        original, _ = arrange(score)
        changed, report = arrange(score, (2, 1))
        _, a = decode(original)
        _, b = decode(changed)
        self.assertEqual(a[3], b[3])
        self.assertEqual(a[0][1][0], b[0][1][0])
        self.assertEqual((a[0][1][1][1], b[0][1][1][1]), (40,52))
        self.assertEqual((a[0][1][2][1], b[0][1][2][1]), (41,53))
        self.assertIn("Unconstrained minimum 94; excess 4", report)
        for selection in ((0,1), (1,2), (9,1)):
            with self.assertRaisesRegex(ValueError, "alternate"):
                arrange(score, selection)
