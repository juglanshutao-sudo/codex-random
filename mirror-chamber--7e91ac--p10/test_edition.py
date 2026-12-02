import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from chamber import trace
from edition import export, read_scene, slides_for, witness

ROOT = Path(__file__).parent
TRI = [[0,0],[1,0],[0,1]]

def field(color):
    return np.uint8([[color]])

class RayTests(unittest.TestCase):
    def test_one_bounce(self):
        hit = trace([.2,.2], [[0,-.4]], TRI, [(1.,0,field([10,20,30,255]))],journal=True)
        self.assertEqual(hit[2].tolist(),[1])
        self.assertEqual(hit[-1][0][0]["mirror"],"A")
        np.testing.assert_allclose(hit[-1][0][0]["xyz"],[.2,0,.5])
        np.testing.assert_allclose(hit[3],[[.2,.2]])

    def test_unfolded_triangle(self):
        # An independent square-wave unfolding of a 45-45-90 prism.
        origin=np.array([.257,.319])
        rays=np.random.default_rng(57).uniform(-7,7,(400,2))
        *_,ends,_,_=trace(origin,rays,TRI,[(1.,0,field([0,0,0,255]))])
        square=1-np.abs((origin+rays)%2-1)
        upper=square.sum(axis=1)>1
        square[upper]=1-square[upper,::-1]
        np.testing.assert_allclose(ends,square,atol=1e-11)

    def test_corner_and_limit_are_explicit(self):
        blank=field([0,0,0,255])
        corner=trace([.25,.25],[[-1,-1]],TRI,[(1.,0,blank)])
        self.assertEqual((corner[1][0],corner[2][0]),(4,0))
        capped=trace([.2,.2],[[0,-.4]],TRI,[(1.,0,blank)],max_bounces=0)
        self.assertEqual((capped[1][0],capped[2][0]),(5,0))

    def test_slide_occlusion(self):
        rays=[[0,0]]
        near=field([90,100,110,255]); clear=field([0,0,0,0]); far=field([50,60,70,255])
        for front,id_,depth in [(near,1,.3),(clear,0,2.)]:
            result=trace([.2,.2],rays,TRI,[(.3,1,front),(2.,0,far)])
            self.assertEqual(int(result[1][0]),id_)
            self.assertEqual(float(result[4][0]),depth)

class EditionTests(unittest.TestCase):
    def test_golden_witnesses_and_pixel_totals(self):
        scene=read_scene(ROOT/"examples/estuary.json"); slides=slides_for(scene)
        folder=ROOT/"evidence/estuary"
        report=json.loads((folder/"manifest.json").read_text())
        w,h=report["width"],report["height"]
        for info,act in zip(report["plates"],scene["acts"],strict=True):
            order=np.array(Image.open(folder/(info["file"]+"-order.png")))
            ids=np.array(Image.open(folder/(info["file"]+"-object.png")))
            self.assertEqual(order.shape,(h,w))
            self.assertEqual(np.bincount(order.ravel()).tolist(),info["order_counts"])
            for ray in info["witnesses"]:
                x,y=ray["pixel"]; self.assertEqual(order[y,x],ray["reflection_order"])
                self.assertEqual(report["map_key"][str(ids[y,x])],ray["object"])
                replay=witness(scene,act,slides,w,h,x,y)
                self.assertEqual(replay["object"],ray["object"])
                self.assertEqual([r["mirror"] for r in replay["mirrors"]],[r["mirror"] for r in ray["mirrors"]])
                np.testing.assert_allclose(replay["hit_xyz"],ray["hit_xyz"],atol=1e-11)

    def test_cli_errors_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); cmd=[sys.executable,str(ROOT/"edition.py"),str(ROOT/"examples/estuary.json")]
            for path in [base/"a",base/"b"]:
                subprocess.run([*cmd,str(path),"--width","160"],check=True,capture_output=True)
            for p in (base/"a").iterdir():
                self.assertEqual(p.read_bytes(),(base/"b"/p.name).read_bytes())
            bad=read_scene(ROOT/"examples/estuary.json"); bad["acts"][0]["origin"]=[1.4,1.4]
            (base/"bad.json").write_text(json.dumps(bad))
            result=subprocess.run([sys.executable,str(ROOT/"edition.py"),str(base/"bad.json"),str(base/"c")],capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertFalse((base/"c").exists())

if __name__=="__main__":
    unittest.main()
