import math
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image

from mirror import ROOT, make, read_source, sample_proof
from optics import Setup,bilinear,paper_to_screen,screen_to_paper
from verify import check


class Geometry(unittest.TestCase):
    def test_center_closed_form(self):
        s=Setup()
        x,y,st=screen_to_paper(s,0.,0.)
        self.assertEqual(st,0)
        self.assertAlmostEqual(x,s.center_x)
        self.assertAlmostEqual(y,s.center_y+s.radius+s.aim*(s.distance-s.radius)/(s.eye_height-s.aim))

    def test_grid_and_signed_reciprocity(self):
        s=Setup()
        u,v=np.meshgrid(np.linspace(-27,27,87),np.linspace(-31,25,69))
        x,y,st=screen_to_paper(s,u,v)
        good=st==0
        ru,rv,valid,_=paper_to_screen(s,x[good],y[good])
        self.assertTrue(valid.all())
        self.assertLess(np.hypot(ru-u[good],rv-v[good]).max(),1e-5)
        self.assertGreater(good.sum(),2000)
        np.testing.assert_allclose(x[:,::-1]-s.center_x,s.center_x-x,atol=1e-8)
        np.testing.assert_allclose(y[:,::-1],y,atol=1e-8)

    def test_analytic_offaxis_stationarity(self):
        s=Setup()
        phi=.8
        q=np.array([s.radius*math.sin(phi),s.radius*math.cos(phi),25.])
        eye=np.array([0,s.distance,s.eye_height])
        n=q.copy()
        n[2]=0
        n/=np.linalg.norm(n)
        v=q-eye
        reflected=v-2*np.dot(v,n)*n
        p=q-reflected*q[2]/reflected[2]
        u,v,good,z=paper_to_screen(s,p[0]+s.center_x,p[1]+s.center_y)
        self.assertTrue(good)
        self.assertAlmostEqual(z,q[2],places=5)
        x,y,st=screen_to_paper(s,u,v)
        self.assertEqual(st,0)
        np.testing.assert_allclose([x-s.center_x,y-s.center_y],p[:2],atol=1e-5)

    def test_visibility_reasons(self):
        cases=[(Setup(),100,0,1),(Setup(),0,-65,2),(Setup(mirror_height=20),0,0,3),
               (Setup(mirror_height=450),0,190,4),(Setup(),0,33,5)]
        for s,u,v,status in cases:
            with self.subTest(status=status):
                self.assertEqual(int(screen_to_paper(s,u,v)[2]),status)
        s=Setup()
        self.assertFalse(bool(paper_to_screen(s,s.center_x,s.center_y)[2]))
        self.assertFalse(bool(paper_to_screen(s,s.center_x,s.center_y-50)[2]))

    def test_validation(self):
        for overrides in [dict(distance=26),dict(radius=0),dict(eye_height=31),dict(center_y=12),dict(aim=math.nan)]:
            with self.assertRaises(ValueError):
                Setup(**overrides)

    def test_bilinear(self):
        gray=np.array([[0,10],[20,30]],dtype=np.uint8)
        rgb=np.repeat(gray[:,:,None],3,axis=2)
        np.testing.assert_array_equal(bilinear(rgb,np.array([.5,1.]),np.array([.5,0.])),[[15]*3,[10]*3])


class Edition(unittest.TestCase):
    def test_pdf_and_mirror(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/"proof"
            source=ROOT/"examples"/"kingfisher.png"
            report=make(source,dst,Setup(),72)
            self.assertEqual(report["visible_fraction"],1.)
            self.assertGreater(report["cross_check"]["rays"],500)
            self.assertEqual({p.name for p in dst.iterdir()},{"plate.pdf","mirror.png","visibility.png","report.json"})
            with self.assertRaises(ValueError):
                make(source,dst,Setup(),72)
            image,actual=check(dst,source,110)
            self.assertEqual(image.size,tuple(report["proof_pixels"]))
            self.assertLess(actual["visible_rgb_mean_absolute_error_0_255"],4)
            with self.assertRaises(ValueError):
                check(dst,ROOT/"examples"/"nautilus.png")

    def test_white_original_and_empty_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"white.png"
            Image.new("RGB",(100,100),"white").save(source)
            dst=Path(tmp)/"white-ink"
            make(source,dst,Setup(),72)
            _,stats=check(dst,source)
            self.assertAlmostEqual(stats["visible_rgb_mean_absolute_error_0_255"],0.,places=2)
            invisible=Path(tmp)/"empty-view"
            make(source,invisible,Setup(mirror_height=.001),72)
            with self.assertRaisesRegex(ValueError,"可见比例"):
                check(invisible,source)

    def test_transparency(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"a.png"
            Image.new("RGBA",(2,3),(0,0,0,0)).save(path)
            self.assertTrue((read_source(path)==255).all())

    def test_invisible_frame(self):
        s=Setup(mirror_height=.001)
        source=np.full((90,100,3),127,np.uint8)
        _,_,report=sample_proof(s,source,source)
        self.assertEqual(report["visible_fraction"],0.)
        self.assertIsNone(report["visible_rgb_mean_absolute_error_0_255"])


if __name__=="__main__":
    unittest.main()
