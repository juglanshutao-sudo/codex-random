import unittest
from fractions import Fraction
from census import DomainError, infer, measure
from witnesses import designs, lookup

class Witnesses(unittest.TestCase):
    def test_boundary_impossible(self):
        for area in [Fraction(5,2),Fraction(199,2)]:
            with self.assertRaisesRegex(DomainError,"separate rings"):
                infer(area,3,0)

    def test_family_geometry(self):
        for _, counts, rings in designs(5):
            m=measure(rings)
            self.assertEqual((m.area,m.boundary,m.interior),counts)

    def test_missing_measurement(self):
        x=lookup(10,32,32)
        self.assertIn(0,x["holes_observed"])
        self.assertIn(1,x["holes_observed"])
        self.assertEqual(lookup(10,32,32,16)["holes_observed"],[1])
