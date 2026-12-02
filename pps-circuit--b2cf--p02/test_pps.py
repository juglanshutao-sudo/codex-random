import itertools
import unittest
from fractions import Fraction as F

from experiment import check
from pps import Unit, design


class DesignTests(unittest.TestCase):
    def test_certainty_and_half_open(self):
        frame = [Unit("A", 2, 0), Unit("B", 1, -1), Unit("C", 1, 2)]
        result = design(frame, 2)
        self.assertEqual([(c["start"], c["sample"]) for c in result["cells"]],
                         [(0, ("A", "B")), (1, ("A", "C"))])
        self.assertEqual(result["variance"], 9)
        check(frame, 2, result)

    def test_all_valid_four_unit_sizes(self):
        for sizes in itertools.product(range(1, 4), repeat=4):
            units = [Unit(str(i), s, F(i-1, 3)) for i, s in enumerate(sizes)]
            for n in range(1, 5):
                with self.subTest(sizes=sizes, n=n):
                    if max(sizes) * n <= sum(sizes):
                        result = design(units, n)
                        check(units, n, result)
                        self.assertEqual(result["variance"], design(units[1:]+units[:1], n)["variance"])
                    else:
                        with self.assertRaises(ValueError):
                            design(units, n)

    def test_invalid_inputs(self):
        for frame, n in [([], 1), ([Unit("", 1, 0)], 1), ([Unit("a", 0, 0)], 1),
                         ([Unit("a", 1, 0)]*2, 1), ([Unit("a", 1, 0)], 2)]:
            with self.assertRaises(ValueError):
                design(frame, n)


if __name__ == "__main__":
    unittest.main()
