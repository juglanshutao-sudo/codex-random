import math
import unittest

from catenary import Span, solve
from slack_span import tension_interval


class UncertaintyTests(unittest.TestCase):
    def test_interval_from_two_known_shapes(self):
        # Width 2, level supports. Scales a=1 and 2 generate the endpoint lengths.
        long, short = 2*math.sinh(1), 4*math.sinh(.5)
        span = Span(0, 0, 2, 0, (long+short)/2, 3)
        interval = tension_interval(span, solve(span), (long-short)/2)
        self.assertAlmostEqual(interval['min_N'], 3)
        self.assertAlmostEqual(interval['max_N'], 6)
        self.assertFalse(interval['touches_chord'])

    def test_crosses_taut_boundary(self):
        span = Span(0, 0, 3, 4, '5.000000001', 1)
        interval = tension_interval(span, solve(span), '0.000001')
        self.assertTrue(interval['touches_chord'])
        self.assertIsNone(interval['max_N'])
        self.assertGreater(interval['min_N'], 0)

    def test_rejects_negative_radius(self):
        span = Span(0, 0, 3, 4, 6, 1)
        with self.assertRaises(ValueError):
            tension_interval(span, solve(span), -1)
