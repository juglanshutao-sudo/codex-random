import unittest
from fractions import Fraction as Q
from itertools import product

from circuit import Band, Part, evaluate


def nodal(vin, top, bottom, load):
    """Independent KCL oracle: sum currents leaving the tap is zero."""
    conductance = 1 / top + 1 / bottom
    if load is not None:
        conductance += 1 / load
    tap = (vin / top) / conductance
    return tap, (vin - tap) / top


class Corners(unittest.TestCase):
    def test_enumerated_kcl_and_interior_points(self):
        supply = Band(Q(47, 10), Q(5), Q(53, 10))
        for a, b in product([Q(2200), Q(47000)], [Q(1000), Q(47000)]):
            top = Part("H", a, Q(1), 1)
            bottom = Part("L", b, Q(5), 1)
            for load in (Band(Q(3300), Q(4700), Q(8200)),
                         Band(Q(3300), Q(10000), None), Band(None, None, None)):
                with self.subTest(top=a, bottom=b, load=load):
                    got = evaluate(supply, load, top, bottom)
                    points = [nodal(*p) for p in product(supply, top.band, bottom.band, load)]
                    volts, currents = zip(*points)
                    self.assertEqual((min(volts), max(volts), max(currents)),
                                     (got.low_v, got.high_v, got.peak_a))
                    self.assertEqual(nodal(supply.nom, a, b, load.nom)[0], got.nom_v)


if __name__ == "__main__":
    unittest.main()
