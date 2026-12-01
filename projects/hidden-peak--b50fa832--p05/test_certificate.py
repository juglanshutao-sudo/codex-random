from fractions import Fraction as F
import unittest
from certificate import integral_bounds


class SharpEnvelopes(unittest.TestCase):
    def test_adversarial_pair_with_identical_samples(self):
        # On each half, tents of slopes ±4 attain the extremes ±1/2 over [0,1].
        self.assertEqual(integral_bounds([(0,0),(F(1,2),0),(1,0)],4),(F(-1,2),F(1,2)))
    def test_maximum_slope_locks_area_and_shift(self):
        self.assertEqual(integral_bounds([(1,5),(0,2)],3),(F(7,2),F(7,2)))
        self.assertEqual(integral_bounds([(0,-7),(1,-7)],0),(F(-7),F(-7)))
    def test_asymmetric_upper_curve_integrated_at_intersection(self):
        samples=[(F(0),F(2)),(F(1,3),F(3)),(F(1),F(2))]
        for sign in (-1,1):
            area=F(0)
            for (a,u),(b,v) in zip(samples,samples[1:]):
                x=(a+b)/2+(v-u)/(2*sign*4)
                y=u+sign*4*(x-a)
                area+=((x-a)*(u+y)+(b-x)*(v+y))/2
            self.assertEqual(area,integral_bounds(samples,4)[int(sign==1)])
    def test_refinement_and_rejections(self):
        wide=integral_bounds([(0,0),(1,0)],2)
        narrow=integral_bounds([(0,0),(F(1,4),0),(1,0)],2)
        self.assertTrue(wide[0]<narrow[0]<narrow[1]<wide[1])
        for samples,limit in [([(0,0),(1,1)],0), ([(0,1),(1,2)],-1),
                              ([(0,0),(0,0),(1,0)],2), ([(F(1,3),0),(1,1)],2)]:
            with self.assertRaises(ValueError): integral_bounds(samples,limit)
