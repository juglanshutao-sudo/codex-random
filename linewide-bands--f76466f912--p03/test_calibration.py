import math
import unittest

import numpy as np
from scipy.stats import f, t

from bands import interval_score, projection
from calibration import arc_width, calibrated, constants, coverage


class TestCalibration(unittest.TestCase):
    def test_review_reference(self):
        target = [[0,.95,.983174808,2.228138852],
                  [.25,.929218445,.975376916,2.439272151],
                  [1,.886147766,.958762643,2.745438290],
                  [4,.867429174,.950342877,2.860182536],
                  [math.inf,.866747907,.95,2.864549184]]
        point,wh = constants(10,.95)
        for r,t_cov,wh_cov,k in target:
            w = arc_width(-r,r)
            np.testing.assert_allclose([coverage(point,10,w),coverage(wh,10,w),calibrated(10,.95,w)],
                                       [t_cov,wh_cov,k],rtol=0,atol=7e-10)

    def test_angle_oracle_asymmetric(self):
        # Independent midpoint integration over the full projective circle:
        # project radial directions onto endpoints or the aligned interior.
        lo,hi=-.17,2.75
        grid = -np.pi/2+np.pi*(np.arange(100000)+.5)/100000
        dist = np.maximum(abs(np.cos(grid-np.arctan(lo))),abs(np.cos(grid-np.arctan(hi))))
        dist[(grid>=np.arctan(lo)) & (grid<=np.arctan(hi))]=1.
        for k in [1.1,2.7454,5.2]:
            reference = f.cdf(k*k/(2*dist**2),2,13).mean()
            self.assertAlmostEqual(reference,coverage(k,13,arc_width(lo,hi)),places=9)

    def test_limits_and_rays(self):
        for df in (1,10,1000000,math.inf):
            for level in (.50,.95,.9999):
                vals = [calibrated(df,level,arc_width(-r,r)) for r in (0,.1,1,4,math.inf)]
                self.assertTrue(np.all(np.diff(vals)>=0))
                np.testing.assert_allclose(vals[::4],constants(df,level))
                for r,k in zip((0,.1,1,4,math.inf),vals):
                    self.assertAlmostEqual(coverage(k,df,arc_width(-r,r)),level,places=11)
        self.assertAlmostEqual(calibrated(1000000,.95,math.pi/2),calibrated(math.inf,.95,math.pi/2),places=4)
        self.assertGreater(arc_width(1e17,math.inf),0)
        self.assertEqual(arc_width(2,math.inf),arc_width(-math.inf,-2))
        self.assertEqual(interval_score(0,3,0,math.inf),3)
        self.assertEqual(interval_score(3,-4,0,math.inf),4)
        self.assertEqual(projection(3,-4,math.inf),4)

    def test_whole_and_point_special_cases(self):
        for df in (1,5,10,90):
            k = 2.354
            self.assertAlmostEqual(coverage(k,df,0),1-2*t.sf(k,df))
            self.assertAlmostEqual(coverage(k,df,math.pi),f.cdf(k*k/2,2,df))
            self.assertEqual(coverage(0,df,1),0)
            self.assertEqual(coverage(math.inf,df,1),1)
