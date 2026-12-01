import unittest

import study
from curve_budget import METHODS


class StudyTests(unittest.TestCase):
    def test_complete_factorial_design(self):
        cells = list(study.cases())
        self.assertEqual(len(cells), 320)
        self.assertEqual(len(set(cells)), 320)

    def test_pulse_labels_match_peaks(self):
        s, events = study.trace('pulse', 2, 7)
        self.assertEqual(events, [38,93,148,203])
        for i in events:
            self.assertEqual(abs(s.y[i]), 1.)
            self.assertEqual(abs(s.y[i+1]), .5)
            self.assertEqual(s.y[i+2], 0.)

    def test_each_evaluation_is_paired(self):
        rows, _ = study.evaluate('sine', 16, 3, 16)
        self.assertEqual({row['method'] for row in rows}, set(METHODS))
        for row in rows:
            self.assertEqual(row['retained'], None)
            self.assertEqual(row['budget'], 16)
            self.assertLessEqual(row['pixel_loss'], 1.)
