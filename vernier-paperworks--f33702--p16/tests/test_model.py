import unittest
from fractions import Fraction as F
from model import Kit, forward, inverse


class Geometry(unittest.TestCase):
    def test_direct_physical_coordinates(self):
        kit = Kit("direct", F(5), 10, 18)
        hits = forward(kit, F(37, 2), F(0))["matches"]
        self.assertEqual([(v["j"], v["m"]) for v in hits], [(7, 10)])
        self.assertEqual(kit.slider_offset(10), 45)

    def test_retrograde_physical_coordinates(self):
        kit = Kit("retrograde", F(5), 10, 18)
        hits = forward(kit, F(37, 2), F(0))["matches"]
        self.assertEqual([(v["j"], v["m"]) for v in hits], [(7, -4)])
        self.assertEqual(kit.slider_offset(10), -55)

    def test_endpoint_alias_and_inverse_ties(self):
        kit = Kit("direct", F(5), 10, 18)
        hits = forward(kit, F(0), F(0))
        self.assertEqual([(v["j"], v["m"]) for v in hits["matches"]], [(0,0), (10,9)])
        self.assertEqual(hits["distinct_nominals_mm"], [F(0)])
        x, tol = F(73, 4), F(1, 4)
        ties = forward(kit, x, tol)
        self.assertEqual([v["j"] for v in ties["matches"]], [6,7])
        self.assertEqual(inverse(kit, [(6,9),(7,10)], tol)["intervals_mm"], [(x,x)])

    def test_inverse_unknown_main_and_empty(self):
        k = Kit("retrograde", F(5), 10, 18)
        self.assertEqual(inverse(k, [(7,None)], F(0), (F(15),F(25)))["intervals_mm"],
                         [(F(37,2),F(37,2)),(F(47,2),F(47,2))])
        self.assertEqual(inverse(k, [(0,0),(7,-4)], F(0))["intervals_mm"], [])

if __name__ == "__main__":
    unittest.main()
