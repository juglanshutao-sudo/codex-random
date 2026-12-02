import math
import random
import unittest
from itertools import product

from codec import encode, decode
from oracle import reference_word, ml_set
from experiment import exact_p, simulate, summarize


class TrellisTests(unittest.TestCase):
    def test_lecture_vector(self):
        self.assertEqual(encode((0, 1, 1, 1)), tuple(map(int, "001101100111")))

    def test_all_words(self):
        for size in range(1, 7):
            for message in product(range(2), repeat=size):
                self.assertEqual(encode(message), reference_word(message))
                volts = [1 - 2 * b for b in encode(message)]
                for mode in ("soft", "hard"):
                    self.assertEqual(decode(volts, mode), message)

    def test_oracle_and_sign_control(self):
        rng = random.Random(177)
        for size in range(1, 7):
            for trial in range(32):
                volts = [rng.choice([-1, 0, 1]) if trial % 2 else rng.gauss(0, 1)
                         for _ in range(2 * (size + 2))]
                hard = decode(volts, "hard")
                self.assertEqual(hard, decode([1 if y >= 0 else -1 for y in volts], "soft"))
                for mode in ("soft", "hard"):
                    self.assertIn(decode(volts, mode), ml_set(volts, mode))

    def test_invalid_inputs(self):
        for volts in ([], [0] * 5, [0] * 7, [math.nan] * 6, [math.inf] * 6):
            with self.assertRaises(ValueError):
                decode(volts, "soft")
        with self.assertRaises(ValueError):
            decode([0] * 6, "unknown")
        with self.assertRaises(ValueError):
            encode((0, 2))

    def test_extreme_binary64_preserves_ml(self):
        self.assertEqual(decode([-1.5e308] * 4 + [1.5e308] * 2, "soft"), (1,))
        # Only the smallest subnormal breaks the tie between the two messages.
        self.assertEqual(decode([1.5e308, -math.ulp(0.), -1.5e308, 0, 0, 0], "soft"), (1,))

    def test_paired_counts(self):
        self.assertEqual(exact_p(0, 0), 1)
        self.assertEqual(exact_p(3, 0), 0.125)
        self.assertEqual(exact_p(0, 3), 1)
        rows = [dict(hard_errors=h, soft_errors=s) for h, s in
                [(0, 0), (1, 0), (2, 1), (0, 3)]]
        result = summarize(rows)
        self.assertEqual(result["hard_only"], 1)
        self.assertEqual(result["soft_only"], 1)
        self.assertEqual(result["hard_fer"], .5)
        self.assertEqual(result["soft_ber"], 4 / 96)

    def test_replay(self):
        self.assertEqual(simulate(2, 44, 37), simulate(2, 44, 37))
        self.assertNotEqual(simulate(0, 44, 37)["rx"], simulate(2, 44, 37)["rx"])


if __name__ == "__main__":
    unittest.main()
