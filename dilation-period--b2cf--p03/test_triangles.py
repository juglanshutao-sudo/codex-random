import itertools
import random
import unittest
from fractions import Fraction as F
from triangles import analyze, family, move


class Triangles(unittest.TestCase):
    def test_reference_and_control(self):
        for d in range(2,13):
            ref=analyze(family(d))
            self.assertEqual(ref['polynomials'],[[str(F(d-1,2)),str(F(d+1,2)),"1"]]*d)
            self.assertEqual(analyze(family(d,True))['period'],d)

    def test_negative_slope_horizontal_edges_and_permutation(self):
        pts=[(F(-7,4),F(-1)),(F(4,3),F(-1)),(F(-1,3),F(1,2))]
        original=analyze(pts)
        for order in itertools.permutations(pts):
            other=analyze(order)
            for field in ['period','area','closed','interior','polynomials']:
                self.assertEqual(original[field],other[field])

    def test_falling_denominator_and_collinearity(self):
        self.assertEqual(analyze(move(family(6),'Cy-',6))['denominator'],3)
        self.assertEqual(analyze(move(family(2),'Cy-',2))['label'],'degenerate')
        self.assertEqual(analyze(move(family(2),'Cy+',2))['label'],'integral')

    def test_witnesses(self):
        res=analyze(move(family(6),'Cx+',6))
        self.assertEqual(res['coef_periods'],[1,1,6])
        self.assertEqual([w['candidate'] for w in res['excluded']],[1,2,3])
        for w in res['excluded']:
            self.assertNotEqual(w['at_r'],w['at_s'])
            self.assertEqual((w['s']-w['r'])%w['candidate'],0)

    def test_random_integer_translations(self):
        gen=random.Random(313)
        for _ in range(20):
            pts=[tuple(F(gen.randrange(-6,7),3) for _ in range(2)) for _ in range(3)]
            a=analyze(pts)
            b=analyze([(x-2,y+3) for x,y in pts])
            self.assertEqual(a.get('closed'),b.get('closed'))
            self.assertEqual(a.get('interior'),b.get('interior'))
