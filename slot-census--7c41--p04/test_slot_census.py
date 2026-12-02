import itertools
import math
import unittest

import numpy as np

from slot_census import METHODS, Observation, classify, feedback, frame_for, random_words, simulate


class Model(unittest.TestCase):
    def test_exact_space(self):
        for n, length in itertools.product(range(5), (1, 2, 4)):
            total = 0
            for assignment in itertools.product(range(length), repeat=n):
                obs, surviving = classify(np.array(assignment, dtype=int), length)
                freq = [assignment.count(i) for i in range(length)]
                self.assertEqual((obs.empty, obs.singles, obs.collisions),
                                 (freq.count(0), freq.count(1), sum(v > 1 for v in freq)))
                self.assertEqual(surviving.tolist(), [freq[i] > 1 for i in assignment])
                total += obs.singles
            theory = n * (1 - 1 / length)**(n-1) if n else 0
            self.assertTrue(math.isclose(total / length**n, theory, abs_tol=1e-12))

    def test_addressed_stream_preserves_tags_and_prefix(self):
        tags = np.arange(24)
        bits = random_words(tags, 981, 3)
        subset = tags[[0, 4, 7, 19]]
        np.testing.assert_array_equal(bits[subset], random_words(subset, 981, 3))
        np.testing.assert_array_equal(bits >> 60, (bits >> 59) >> 1)

    def test_missing_budget_is_not_inventory_complete(self):
        for n in (0, 1, 10):
            result, frames = simulate(n, 0, "fixed", 16, 15, True)
            self.assertEqual((result["completed"], result["cost"], frames), (False, 15, []))
        for n in (0, 1):
            result, _ = simulate(n, 0, "schoute", 32, 32)
            self.assertEqual((result["completed"], result["cost"], result["remaining"]), (True, 32, 0))

    def test_terminal_and_frame_ledger(self):
        for n, strategy, seed in itertools.product((0, 1, 5, 64, 512), METHODS, range(4)):
            r, hist = simulate(n, seed, strategy, 32, 300, True)
            self.assertEqual(sum(h["length"] for h in hist), r["spent"])
            self.assertEqual(n - r["remaining"], sum(h["singles"] for h in hist))
            self.assertLessEqual(r["spent"], 300)
            for h in hist:
                self.assertEqual(h["empty"]+h["singles"]+h["collisions"], h["length"])
                self.assertEqual(h["before"]-h["singles"], h["remaining"])
            self.assertEqual(r["completed"], not hist[-1]["collisions"])

    def test_tuned_comparator_shares_first_probe(self):
        for n in (1, 32, 128, 512):
            adaptive, frames = simulate(n, 17, "schoute", trace=True)
            tuned, other = simulate(n, 17, "fixed", trace=True, fixed_after_first=64)
            for key in ("singles", "collisions", "empty", "remaining"):
                self.assertEqual(other[0][key], frames[0][key])
            self.assertTrue(all(row["length"] == 64 for row in other[1:]))
            baseline = simulate(n, 17, "fixed", trace=True)
            self.assertEqual(baseline, simulate(n, 17, "fixed", trace=True, fixed_after_first=32))
        with self.assertRaises(ValueError):
            simulate(8, 0, "schoute", fixed_after_first=32)

    def test_feedback_and_saturation(self):
        self.assertEqual(frame_for(3), 4)
        self.assertEqual(feedback("schoute", Observation(32, 0, 0, 32))[0], 64)
        self.assertEqual(feedback("vacancy", Observation(32, 0, 0, 32)), (64, 64))
        self.assertEqual(feedback("fixed", Observation(32, 0, 0, 32)), (32, None))


if __name__ == "__main__":
    unittest.main()
