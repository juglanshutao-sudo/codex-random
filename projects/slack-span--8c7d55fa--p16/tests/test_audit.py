from dataclasses import replace
from math import cosh, sinh
import unittest

from audit import audit
from catenary import Span, solve


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.curve = solve(Span(-1, 0, 3, 2*(cosh(1.5)-cosh(.5)),
                                2*(sinh(1.5)+sinh(.5)), 6))
        self.rows = list(self.curve.marks(8))

    def test_quadrature_closes(self):
        result = audit(self.curve, self.rows, self.curve.supports())
        self.assertTrue(result['passed'], result)
        self.assertLess(result['max_mark_arc_error_m'], 1e-8)
        self.assertLess(abs(result['moment_about_left_Nm']), 1e-7)

    def test_detects_corrupt_mark(self):
        self.rows[4] = replace(self.rows[4], x_m=self.rows[4].x_m+.02)
        self.assertFalse(audit(self.curve, self.rows, self.curve.supports())['passed'])

    def test_detects_swapped_support_shares(self):
        supports = self.curve.supports()
        supports[0]['ry_N'], supports[1]['ry_N'] = supports[1]['ry_N'], supports[0]['ry_N']
        result = audit(self.curve, self.rows, supports)
        self.assertFalse(result['passed'])
        self.assertAlmostEqual(result['force_y_N'], 0)
        self.assertGreater(abs(result['moment_about_left_Nm']), 1)
