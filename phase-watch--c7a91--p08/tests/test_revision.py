from fractions import Fraction as F
import unittest
from extended import excel_time
import phase_math as pm

class RevisionTests(unittest.TestCase):
    def test_fractional_seconds_and_meridiem(self):
        for suffix in ['PM','p.m.','p.m']:
            base='01/01/2000 12:00:'
            self.assertEqual(excel_time(base+'0.5 '+suffix)-2451545, F(1,172800))
            self.assertEqual(excel_time(base+'05 '+suffix)-2451545, F(5,86400))
        self.assertEqual(excel_time("12/31/2007 12:59:59 a.m"), excel_time("12/31/2007 12:59:59 AM"))
        with self.assertRaises(ValueError):
            excel_time('0.1/01/2000 12:00 PM')

    def test_minimax_by_grid(self):
        for mask in range(1,128):
            phases={F(i,7) for i in range(7) if mask >> i & 1}
            plans=pm.one_more(phases)
            brute=min(pm.largest_arcs(phases|{F(i,14)})[0].width for i in range(14))
            for midpoint,width in plans:
                self.assertEqual(width, brute)
                self.assertEqual(pm.largest_arcs(phases|{midpoint})[0].width, width)
        self.assertEqual(pm.one_more(set()),[])
