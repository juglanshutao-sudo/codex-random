import itertools
from fractions import Fraction
import unittest

from orchard import Filter, Layout, block_fpr, conditional_fpr, finite_fpr, hash_words, positions


def enumerate_model(width, probes, inserts, masses):
    """Enumerate all insert and query vectors; store their actual sets of (block, bit)."""
    outcomes = [(frozenset((j, x) for x in draws), mass / width**probes)
                for j, mass in enumerate(masses)
                for draws in itertools.product(range(width), repeat=probes)]
    probability = Fraction()
    for history in itertools.product(outcomes, repeat=inserts):
        occupied = frozenset().union(*(draw for draw, _ in history))
        weight = Fraction(1)
        for _, mass in history:
            weight *= mass
        probability += weight * sum(mass for query, mass in outcomes if query <= occupied)
    return probability


class OrchardTests(unittest.TestCase):
    def test_uniform_and_unequal_routing_against_enumeration(self):
        for masses in ([Fraction(1)], [Fraction(1, 2)] * 2, [Fraction(3, 4), Fraction(1, 4)]):
            for width, probes, inserts in [(2, 2, 1), (3, 2, 2), (2, 3, 1), (2, 1, 0)]:
                with self.subTest(masses=masses, width=width, probes=probes, inserts=inserts):
                    predicted = sum(float(p) * block_fpr(width, probes, inserts, p.numerator, p.denominator)
                                    for p in masses)
                    self.assertAlmostEqual(predicted, float(enumerate_model(width, probes, inserts, masses)))

    def test_bitmap_and_set_of_positions_agree(self):
        for layout in (Layout(256, 256, 1), Layout(256, 8, 6, "skew"), Layout(256, 32, 4)):
            with self.subTest(layout=layout):
                f = Filter(layout)
                reference = set()
                for i in range(90):
                    indices = positions(layout, hash_words(str(i).encode(), 99))
                    self.assertTrue(all(0 <= index < layout.bits for index in indices))
                    self.assertEqual(len({index // layout.block for index in indices}), 1)
                    self.assertEqual(f.contains(indices), set(indices) <= reference)
                    if i % 3:
                        f.add(indices)
                        f.add(indices)
                        reference.update(indices)
                        self.assertTrue(f.contains(indices))
                self.assertEqual(sum(f.occupancy()), len(reference))
                self.assertEqual(len(f.bitmap) * 8, layout.bits)

    def test_conditional_model_and_degenerate_filters(self):
        layout = Layout(32, 8, 2, "skew")
        self.assertAlmostEqual(conditional_fpr(layout, [8, 0, 0, 0]), 0.75)
        self.assertAlmostEqual(conditional_fpr(layout, [0, 8, 8, 8]), 0.25)
        self.assertEqual(finite_fpr(layout, 0), 0.0)
        self.assertAlmostEqual(finite_fpr(layout, 1_000_000), 1.0)

    def test_invalid_geometry(self):
        for args in [(20, 8, 2), (32, 16, 7), (64, 24, 4), (32, 16, 2, "skew")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Layout(*args)


if __name__ == "__main__":
    unittest.main()
