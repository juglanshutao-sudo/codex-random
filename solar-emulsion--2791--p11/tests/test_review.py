from datetime import date, timedelta
from types import SimpleNamespace
import unittest
import numpy as np
import emulsion as e

class Review(unittest.TestCase):
    def test_zenith_coverage(self):
        a=SimpleNamespace(lat=.8, lon=0, facing=180, fov=300, top=90, weather='clear', seed=71)
        mask=e.landscape(1200,768,90,'flat')
        dense,_=e.collect(a,date(2025,3,21),1,mask,step=.5/60,adaptive=False)
        out,rows=e.collect(a,date(2025,3,21),1,mask)
        hit=dense[:37]>1e-10
        self.assertGreater(((out[:37]>1e-10)&hit).sum()/hit.sum(),.985)
        self.assertLess(abs(out.sum()-dense.sum()),.35)
        self.assertAlmostEqual(out.sum(),rows[0][-1],places=6)
        self.assertFalse(out[mask].any())

    def test_continuous_midnight(self):
        for i in range(35):
            d=date(2025,5,20)+timedelta(days=i)
            q=d+timedelta(days=1)
            for dt,lim in [(0,1e-12),(1/6,.02)]:
                p=e.transmission(d,192,np.array([1440.-dt]),'seeded')[0]
                n=e.transmission(q,192,np.array([dt]),'seeded')[0]
                self.assertLess(abs(p-n),lim)
        for w,v in [('clear',1),('overcast',0)]:
            np.testing.assert_equal(e.transmission(q,192,np.arange(1440.),w),v)

    def test_overlap_and_camera_seam(self):
        d=date(2025,6,21)
        a=SimpleNamespace(lat=80,lon=-180,facing=180,fov=30,top=90,weather='seeded',seed=71)
        mask=e.landscape(320,205,90,'flat')
        first,_=e.collect(a,d,1,mask)
        second,_=e.collect(a,d+timedelta(days=1),1,mask)
        both,_=e.collect(a,d,2,mask)
        np.testing.assert_allclose(first+second,both,atol=1e-12)
        # The northward midnight segment is behind this south-facing camera.
        az,alt=e.sun(d,np.array([0.,1439.]),a.lat,a.lon)
        self.assertFalse(e.project(az,alt,180,30,320,205,90)[2].any())
