import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

import almanac as a


class EditionTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)

    def recipe(self,frames, times, **changes):
        manifest=self.folder/"index.csv"
        rows=["seconds,path"]
        for i,(pixels,t) in enumerate(zip(frames,times)):
            p=self.folder/f"f{i}.png"
            Image.fromarray(np.asarray(pixels,dtype="uint8")).save(p)
            rows.append(f"{t},{p.name}")
        manifest.write_text("\n".join(rows))
        out=self.folder/"locked.json"
        spec=a.make_recipe(manifest,out,"sweep",0,.2,1,[.5,.5],[[0,0],[1,1]],[0,0],None)
        spec.update(changes)
        out.write_text(json.dumps(spec))
        return spec,out

    def test_irregular_clock_blends_linear_light(self):
        frames=[np.full((1,5,3),n,dtype="uint8") for n in (0,255,0)]
        spec,_=self.recipe(frames,[-5,-4, -1])
        im,t=a.composite(spec,self.folder)
        self.assertEqual(list(np.asarray(im)[0,:,0]),[0,255,213,156,0])
        np.testing.assert_equal(t,[[0,.25,.5,.75,1]])

    def test_alpha_has_no_hidden_blue_fringe(self):
        red,blue=[[[255,0,0,255]]],[[[0,0,255,0]]]
        spec,_=self.recipe([red,blue],[0,1],size=[3,1])
        im,_=a.composite(spec,self.folder)
        self.assertEqual([tuple(px) for px in np.asarray(im)[0]],[(255,0,0,255),(255,0,0,128),(0,0,0,0)])

    def test_pixel_interpolation_clamped_drift(self):
        frame=[[[0,0,0],[255,255,255]]]
        spec,_=self.recipe([frame,frame],[0,1],size=[5,1],drift_px=[2,0])
        im,_=a.composite(spec,self.folder)
        self.assertEqual(list(np.asarray(im)[0,:,0]),[0,0,188,255,255])

    def test_axes_reverse_and_knots(self):
        spec,_=self.recipe([[[[1,2,3]]]]*2,[0,1],size=[5,3])
        spec['field']['angle']=180
        _,_,t=a.field_array(spec)
        np.testing.assert_allclose(t[0],[1,.75,.5,.25,0])
        spec['field'].update(angle=90,knots=[[0,1],[.5,0],[1,1]])
        _,_,t=a.field_array(spec)
        np.testing.assert_equal(t[:,2],[1,0,1])

    def test_iris_uses_physical_pixels(self):
        spec,_=self.recipe([[[[1,2,3]]]]*2,[0,1],size=[5,3])
        spec['field']['kind']='iris'
        _,_,t=a.field_array(spec)
        self.assertEqual(t[1,2],0)
        self.assertEqual(t[0,2],t[1,1])
        self.assertEqual(t[0,0],1)

    def test_lock_replay_and_map(self):
        _,recipe=self.recipe([[[[0,0,0]]],[[[255,255,255]]]],[1,8],size=[4,2])
        one,two=self.folder/"one",self.folder/"two"
        self.assertEqual(a.export(recipe,one),a.export(recipe,two))
        for p in one.iterdir():
            self.assertEqual(p.read_bytes(),(two/p.name).read_bytes())
        with Image.open(one/"time-16.png") as img:
            self.assertEqual(list(np.asarray(img)[0]),[0,21845,43690,65535])
        (self.folder/"f1.png").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"digest"):
            a.export(recipe,self.folder/"broken")
        self.assertFalse((self.folder/"broken").exists())
        with self.assertRaisesRegex(ValueError,"already exists"):
            a.export(recipe,one)

    def test_shutter_integrates_irregular_ramp(self):
        # With one bright frame at t=1, the triangular pulse has area 2 seconds.
        frames=[np.full((1,3,3),n,dtype="uint8") for n in (0,255,0)]
        spec,recipe=self.recipe(frames,[11,12,15],shutter_s=8)
        im,_=a.composite(spec,self.folder)
        self.assertEqual(list(np.asarray(im)[0,:,0]),[188,188,188])
        q=a.probe(recipe,0,0)
        self.assertEqual(q["window_s"],[11,15])
        np.testing.assert_allclose([f["weight"] for f in q["frames"]],[.125,.5,.375])
        with self.assertRaisesRegex(ValueError,"pixel"):
            a.probe(recipe,3,0)

    def test_integrated_basis_against_piecewise_quadrature(self):
        rng=np.random.default_rng(41239)
        for frame_count in (3,8,31):
            clock=np.r_[0,np.cumsum(rng.uniform(.013,1,size=frame_count-1))]
            values=rng.random(frame_count)
            centers=np.r_[rng.random(35),0,1]
            for width in (.037,.5,3,20):
                got=np.zeros(len(centers))
                mass=np.zeros(len(centers))
                for i,(idx,left,right) in enumerate(a.exposure_intervals(centers,clock,width)):
                    self.assertTrue(np.all(left>=0) and np.all(right>=0))
                    mass[idx]+=left+right
                    got[idx]+=left*values[i]+right*values[i+1]
                expected=[]
                for t in centers*clock[-1]:
                    lo,hi=max(0,t-width/2), min(clock[-1],t+width/2)
                    cuts=np.r_[lo,clock[(clock>lo)&(clock<hi)],hi]
                    expected.append(np.trapezoid(np.interp(cuts,clock,values),cuts)/(hi-lo))
                np.testing.assert_allclose(got,expected,atol=2e-14,rtol=2e-14)
                np.testing.assert_allclose(mass,np.ones_like(mass),atol=2e-14,rtol=2e-14)

    def test_large_origin_time_key_carries_distinct_tick_text(self):
        from unittest.mock import patch
        from PIL import ImageDraw
        spec,_=self.recipe([[[[1,2,3]]]]*2,[100000000,100000008])
        labels=[]
        draw_text=ImageDraw.ImageDraw.text
        def record(draw,xy,txt,*args,**kwargs):
            labels.append(txt)
            return draw_text(draw,xy,txt,*args,**kwargs)
        with patch.object(ImageDraw.ImageDraw,"text",record):
            a.atlas_map(np.array([[0.,1.]]),spec)
        self.assertTrue({"0 s","2 s","4 s","6 s","8 s"}<=set(labels))
        self.assertIn("Elapsed seconds from 100000000.0 s",labels)

    def test_bad_clock_and_curve(self):
        spec,_=self.recipe([[[[1,2,3]]]]*2,[0,1])
        for t in (0,-1,float("nan"),float("inf")):
            spec['frames'][-1]['seconds']=t
            with self.assertRaises(ValueError):
                a.validate(spec)
        spec['frames'][-1]['seconds']=1
        spec['field']['knots']=[[0,.2],[0,.8],[1,1]]
        with self.assertRaisesRegex(ValueError,"positions"):
            a.validate(spec)


if __name__=="__main__":
    unittest.main()
