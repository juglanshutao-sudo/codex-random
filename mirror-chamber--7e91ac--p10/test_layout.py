import unittest
from PIL import Image, ImageDraw
from print_layout import plate_layout, order_proof, order_color

class PrintTests(unittest.TestCase):
    def test_long_title_and_colophon_never_overlap(self):
        for w in [160,161,240,319,400,720,2400]:
            size,(left,top),rule,blocks=plate_layout(w,round(w*.73),"W"*32,1,6,48)
            draw=ImageDraw.Draw(Image.new("L",size))
            boxes=[draw.textbbox((x,y),txt,font=font,anchor="lt") for x,y,txt,font in blocks]
            for i,(x0,y0,x1,y1) in enumerate(boxes):
                self.assertTrue(0<=x0<x1<=size[0] and 0<=y0<y1<=size[1])
                self.assertTrue(y1<=top or y0>rule)
                for a,b,c,d in boxes[:i]:
                    self.assertTrue(x0>=c or a>=x1 or y0>=d or b>=y1,(w,boxes[i],(a,b,c,d)))

    def test_numeric_legend_extends_under_original_field(self):
        field=Image.new("RGB",(160,117),"black")
        proof=order_proof(field,list(range(49)),1)
        self.assertGreater(proof.height,field.height+100)
        pixels={color for _,color in proof.getcolors(maxcolors=proof.width*proof.height)}
        for k in range(49):
            self.assertIn(order_color(k),pixels)

class RayStudyTests(unittest.TestCase):
    def test_pair_reaches_same_plane_via_distinct_words(self):
        from pathlib import Path
        import json
        import numpy as np
        root=Path(__file__).parent
        doc=json.loads((root/"examples/estuary.json").read_text())
        manifest=json.loads((root/"evidence/estuary/manifest.json").read_text())
        study=manifest["ray_study"]
        a,b=study["witnesses"]
        self.assertEqual(a["object"],b["object"])
        self.assertEqual(a["hit_xyz"][2],b["hit_xyz"][2])
        self.assertNotEqual(a["reflection_order"],b["reflection_order"])
        self.assertAlmostEqual(np.linalg.norm(np.array(a["hit_xyz"])-b["hit_xyz"]),study["stage_hit_distance"])
        self.assertLess(study["stage_hit_distance"],.003)
        verts=np.asarray(doc["mirrors"])
        for ray in (a,b):
            # Unfold the physical hit through the wall word in reverse order.
            # Its image then lies on the original straight camera ray.
            virtual=np.array(ray["hit_xyz"][:2])
            for event in reversed(ray["mirrors"]):
                j="ABC".index(event["mirror"]); v=verts[j]; side=verts[(j+1)%3]-v
                projection=v+np.dot(virtual-v,side)*side/np.dot(side,side)
                virtual=2*projection-virtual
            origin=np.asarray(ray["origin_xyz"][:2])
            direct=(virtual-origin)/ray["hit_xyz"][2]
            np.testing.assert_allclose(direct,ray["slope_xy_per_z"],atol=1e-10)

    def test_one_order_field(self):
        import numpy as np
        from edition import read_scene,slides_for
        from ray_study import select_pixels
        from pathlib import Path
        doc=read_scene(Path(__file__).parent/"examples/estuary.json")
        act={**doc["acts"][0],"span":.25}
        from edition import render
        slides=slides_for(doc)
        _,ids,orders=render(doc,act,slides,160,117)
        self.assertEqual(int(orders.max()),0)
        self.assertEqual(len(select_pixels(doc,act,slides,ids,orders)),1)
