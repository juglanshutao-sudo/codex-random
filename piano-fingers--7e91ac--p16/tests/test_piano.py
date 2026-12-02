import itertools
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
try:
    import piano
except ModuleNotFoundError:
    piano = None


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(piano, "offline trainer/decoder is required")
        self.rows = [
            ("first", "R", (60, 62, 64, 65), (1, 2, 3, 4)),
            ("mirror", "L", (55, 53, 51, 50), (1, 2, 3, 4)),
            ("repeat", "R", (62, 62, 60), (2, 2, 1)),
        ]
        self.model = piano.fit(self.rows)

    def test_pin_and_marginals_match_enumeration(self):
        notes = (60, 62, 62, 60)
        for hand in ("R", "L"):
            for pins in ({}, {2: 4}, {0: 2, 3: 3}):
                actual = piano.decode(self.model, notes, hand, pins)
                candidates = [(piano.path_score(self.model, notes, hand, path), path)
                              for path in itertools.product(range(1, 6), repeat=len(notes))
                              if all(path[i] == f for i, f in pins.items())]
                self.assertAlmostEqual(actual["log_score"], max(s for s, _ in candidates))
                weights = [(math.exp(s), path) for s, path in candidates]
                z = sum(w for w, _ in weights)
                for i, probs in enumerate(actual["marginals"]):
                    for f, prob in enumerate(probs, 1):
                        gold = sum(w for w, path in weights if path[i] == f) / z
                        self.assertAlmostEqual(gold, prob)

    def test_training_labels_change_the_fitted_prediction(self):
        alt = piano.fit([(i, h, n, tuple(6-f for f in fs)) for i, h, n, fs in self.rows])
        one = piano.decode(self.model, (60, 62, 64, 65), "R", {})
        two = piano.decode(alt, (60, 62, 64, 65), "R", {})
        self.assertEqual(one["fingers"], [1, 2, 3, 4])
        self.assertEqual(two["fingers"], [5, 4, 3, 2])

    def test_pins_and_notes_rejected(self):
        for pins in ({0: 6}, {2: 1}, {-1: 3}):
            with self.assertRaises(ValueError):
                piano.decode(self.model, (60, 61), "R", pins)
        for notes in ((), (20,), (109,), (True,)):
            with self.assertRaises(ValueError):
                piano.decode(self.model, notes, "R", {})

    def test_single_note_and_distant_note(self):
        self.assertEqual(piano.decode(self.model, (60,), "L", {0: 5})["fingers"], [5])
        out = piano.decode(self.model, (21, 108), "R", {})
        self.assertTrue(math.isfinite(out["log_score"]))

    def test_note_names(self):
        self.assertEqual(piano.parse_notes("A0 Bb3 C#4 60 C8"), (21, 58, 61, 60, 108))

    def test_contour_audit_blocks_train_test_transforms(self):
        for notes in ((72, 74, 76, 77), (60, 58, 56, 55), (65, 64, 62, 60)):
            with self.assertRaises(ValueError):
                piano.audit(self.rows, [("other", "R", notes, (1, 2, 3, 4))])


if __name__ == "__main__":
    unittest.main()
