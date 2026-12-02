import itertools
import random
import unittest

from breakwater import first_fit, measure, optimize


class ReflowTest(unittest.TestCase):
    def test_exhaustive_oracle(self):
        rng = random.Random(90)
        for _ in range(120):
            n = rng.randint(1, 9)
            lengths = [rng.randint(1, 7) for _ in range(n)]
            old = set(rng.sample(range(1, n), rng.randrange(n)))
            width = rng.randint(7, 17)
            scores = []
            p = rng.choice([0, 4, 16, 64])
            for flags in itertools.product((False, True), repeat=n-1):
                cuts = tuple(i + 1 for i, value in enumerate(flags) if value)
                bounds = (0, *cuts, n)
                line_widths = [sum(lengths[i:j])+j-i-1 for i, j in zip(bounds, bounds[1:])]
                if max(line_widths) <= width:
                    scores.append(sum((width-v)**2 for v in line_widths[:-1]) + p*len(old ^ set(cuts)))
            solution = optimize(lengths, width, old, p)
            a, b = measure(lengths, width, solution, old)
            self.assertEqual(a + b*p, min(scores))

    def test_tradeoff_witness(self):
        old = optimize([2, 5, 2, 8, 8, 8, 7, 7], 16)
        lengths = [2, 5, 2, 12, 8, 8, 7, 7]
        self.assertEqual(measure(lengths, 16, optimize(lengths, 16), old), (105, 2))
        self.assertEqual(measure(lengths, 16, optimize(lengths, 16, old, 16), old), (129, 0))

    def test_fit_and_free_final_line(self):
        self.assertEqual(first_fit([2, 2, 3], 5), (2,))
        self.assertEqual((), optimize([1, 3], 5))
        self.assertEqual((0, 0), measure([1, 3], 5, (), ()))

    def test_bad_input(self):
        for lengths, width in [([11],10),([],8),([0],10)]:
            with self.assertRaises(ValueError):
                optimize(lengths, width)
        with self.assertRaises(ValueError):
            optimize([3], 3, (), -1)


if __name__ == "__main__":
    unittest.main()
