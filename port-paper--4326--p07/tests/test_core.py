import math
import unittest
from portpaper import parse, metrics


class Core(unittest.TestCase):
    def test_three_encodings(self):
        sources = [
            '# GHz S RI R 50\n1 0 0 0 .5 -.25 0 -1 0',
            '# MHz S MA R 50\n1000 0 0 .5 90 .25 180 1 180',
            '# kHz S DB R 50\n1000000 -inf 0 -6.020599913279624 90 -12.041199826559248 180 0 180',
        ]
        for source in sources:
            options, (p,) = parse(source)
            self.assertEqual(p.hz, 1e9)
            for actual, expected in zip((p.s11,p.s12,p.s21,p.s22),(0,-.25,.5j,-1)):
                self.assertAlmostEqual(abs(actual-expected), 0, places=14)
            rl1, rl2, delta = metrics(p)
            self.assertEqual(rl1, math.inf)
            self.assertEqual(rl2, 0)
            self.assertAlmostEqual(delta, math.sqrt(.3125))
