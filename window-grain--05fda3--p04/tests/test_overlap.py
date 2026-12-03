import unittest
import numpy as np
from disk_overlap import torus_disk_variance
from v0_check import midpoint_variance, small_disk_variance

class Overlap(unittest.TestCase):
    def test_large_periodic_images(self):
        points=np.array([[.02,.02],[.52,.52],[.52,.02],[.02,.52]])
        for r in [.25,.4,.5]:
            self.assertAlmostEqual(torus_disk_variance(points,r),midpoint_variance(points,r,n=400),delta=.002)
        self.assertAlmostEqual(torus_disk_variance(points,.16),small_disk_variance(points,.16))
    def test_coincident_points(self):
        p=np.pi*.5**2
        self.assertAlmostEqual(torus_disk_variance([[.9,.1],[.9,.1]],.5),4*p*(1-p))
