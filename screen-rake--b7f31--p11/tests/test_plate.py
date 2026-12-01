import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from screen_rake import Recipe, hatch, read_plate, render, fit_box, INK, SVG, shorten_route, stats

ROOT = Path(__file__).resolve().parents[1]


class PlateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="screen-rake-test-")
        self.addCleanup(self.temporary.cleanup)
        self.out = Path(self.temporary.name)

    def test_every_direction_and_physical_nib_inside_fitted_bounds(self):
        config = Recipe("black.png", paper_mm=[66,57], margin_mm=5.2,
                        angles_deg=[0,90,-37,126,179.97], nib_mm=.42)
        layers, box = hatch(np.zeros((27,83)),config)
        for angle, paths in zip(config.angles_deg, layers):
            self.assertTrue(paths)
            for x,y,u,v in paths:
                delta = abs((math.degrees(math.atan2(v-y,u-x))-angle+90)%180-90)
                self.assertLess(delta,.01)
                for xx,yy in ((x,y),(u,v)):
                    self.assertGreaterEqual(xx-config.nib_mm/2,box[0]-.00001)
                    self.assertGreaterEqual(yy-config.nib_mm/2,box[1]-.00001)
                    self.assertLessEqual(xx+config.nib_mm/2,box[2]+.00001)
                    self.assertLessEqual(yy+config.nib_mm/2,box[3]+.00001)

    def test_white_slit_preserved_and_uniform_black_spans_whole_row(self):
        cfg = Recipe("slit",paper_mm=[50,50], margin_mm=0, angles_deg=[0])
        stripe = np.zeros((100,100))
        stripe[:,40:60] = 255
        paths = hatch(stripe,cfg)[0][0]
        self.assertGreater(len(paths),90)
        for x,y,u,v in paths:
            self.assertTrue(max(x,u)<20.5 or min(x,u)>29.5)
            self.assertGreater(abs(u-x),19)
            self.assertEqual(y,v)

    def test_absolute_black_and_white(self):
        config = Recipe("unused")
        self.assertFalse(any(hatch(np.full((6,8),255),config)[0]))
        for layer in hatch(np.zeros((6,8)),config)[0]:
            self.assertGreater(len(layer),30)

    def test_gray_layer_order(self):
        config = Recipe("unused", paper_mm=[70,62], margin_mm=3)
        counts = []
        for value in [255,224,192,160,128,96,64,32,0]:
            layers,_ = hatch(np.full((40,40),value),config)
            counts.append([len(layer) for layer in layers])
        self.assertEqual(counts,sorted(counts))
        self.assertEqual(counts[1][1:], [0,0])
        self.assertGreater(counts[-2][-1],0)

    def test_darkness_curve_changes_ink(self):
        config = Recipe("unused", angles_deg=[30,120])
        src = np.full((30,40),128)
        first = sum(map(len,hatch(src,config)[0]))
        config.gamma = 2
        self.assertLess(sum(map(len,hatch(src,config)[0])),first)

    def test_rgb_alpha_and_16bit_input(self):
        plate = self.out/"trans.png"
        im = Image.new("RGBA",(2,1),(0,0,0,0))
        im.putpixel((1,0),(0,0,0,255))
        im.save(plate)
        np.testing.assert_array_equal(read_plate(plate),[[255,0]])
        img16 = self.out/"gray16.png"
        Image.fromarray(np.array([[0,32768,65535]],dtype=np.uint16)).save(img16)
        np.testing.assert_allclose(read_plate(img16),[[0,127.5,255]],atol=.01)

    def test_high_depth_netpbm_preserves_gray_in_export(self):
        for maximum in (1023, 65535):
            with self.subTest(maximum=maximum):
                samples = [0, maximum//4, maximum//2, 3*maximum//4, maximum]
                values = np.tile(np.repeat(samples, 12), (60,1)).astype(">u2")
                plate = self.out/f"ramp-{maximum}.pgm"
                plate.write_bytes(f"P5\n60 60\n{maximum}\n".encode()+values.tobytes())
                decoded = read_plate(plate)
                np.testing.assert_allclose(decoded[0,::12], [0,63.75,127.5,191.25,255], atol=.26)
                cfg = Recipe(plate.name, paper_mm=[64,64], margin_mm=2,
                             angles_deg=[90], nib_mm=.4, spacing_mm=.8)
                lines = hatch(decoded,cfg)[0][0]
                counts = [sum(j <= (x-2)/12 < j+1 for x,_,_,_ in lines) for j in range(5)]
                self.assertTrue(all(a>b for a,b in zip(counts,counts[1:])), counts)

    def test_xml_invalid_title_preserves_prior_vector(self):
        image = self.out/"source.png"
        Image.new("L",(8,8),92).save(image)
        recipe = self.out/"plate.json"
        vector = self.out/"valid.svg"
        recipe.write_text(json.dumps({"image":image.name,"title":"北岬 🖋"}))
        render(recipe,vector)
        original = vector.read_bytes()
        for bad in ("Proof\ufffe", "Study\uffff", "bad\ud800"):
            recipe.write_text(json.dumps({"image":image.name,"title":bad}))
            with self.assertRaisesRegex(ValueError,"title"):
                render(recipe,vector)
            self.assertEqual(vector.read_bytes(),original)
        ET.fromstring(vector.read_bytes())

    def test_init_edit_render_reopen_and_repeat_from_external_directory(self):
        image = self.out/"original & plate.png"
        Image.new("L",(50,30),23).save(image)
        job = self.out/"jobs"
        job.mkdir()
        recipe = job/"edition.json"
        def cli(*args):
            return subprocess.run([sys.executable,str(ROOT/"screen_rake.py"),*map(str,args)],
                                  cwd=self.out,text=True,capture_output=True)
        self.assertEqual(cli("init",image,recipe).returncode,0)
        data = json.loads(recipe.read_text())
        self.assertEqual(data["image"],"../original & plate.png")
        data.update(title="Study & revision",angles_deg=[15,117])
        recipe.write_text(json.dumps(data))
        vector = self.out/"out.svg"
        first = cli("render",recipe,vector)
        self.assertEqual(first.returncode,0, first.stderr)
        svg = vector.read_bytes()
        root = ET.fromstring(svg)
        self.assertEqual(root.get("width"),"160mm")
        groups = root.findall(f"{{{SVG}}}g")
        self.assertEqual([g.get(f"{{{INK}}}groupmode") for g in groups],["layer","layer"])
        self.assertEqual(root.find(f"{{{SVG}}}title").text,data["title"])
        self.assertEqual(sum(map(len,groups)),json.loads(first.stdout)["paths"])
        self.assertEqual(cli("render",recipe,vector).stdout,first.stdout)
        self.assertEqual(vector.read_bytes(),svg)
        data["spacing_mm"] = -1
        recipe.write_text(json.dumps(data))
        self.assertNotEqual(cli("render",recipe,vector).returncode,0)
        self.assertEqual(vector.read_bytes(),svg)

    def test_route_keeps_layer_geometry_and_never_lengthens_travel(self):
        rng = np.random.default_rng(24)
        config = Recipe("none", paper_mm=[24,36], margin_mm=2)
        for counts in ([0], [1], [1,0,1], [10,5], [57,0,111]):
            layers = [[tuple(map(float,p)) for p in rng.uniform(0,100,(n,4))] for n in counts]
            routed = shorten_route(layers)
            def canonical(layer):
                return sorted(tuple(sorted((p[:2],p[2:]))) for p in layer)
            self.assertEqual([canonical(s) for s in layers], [canonical(s) for s in routed])
            self.assertLessEqual(stats(routed,config,[0,0,1,1])["between_paths_mm"],
                                 stats(layers,config,[0,0,1,1])["between_paths_mm"])

    def test_invalid_settings_and_missing_image(self):
        for kwargs in [dict(paper_mm=[10,10],margin_mm=5), dict(spacing_mm=.2,nib_mm=.3),
                       dict(angles_deg=[2,182]), dict(gamma=float("nan")),
                       dict(paper_mm="A4"), dict(sample_mm=False)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Recipe("a",**kwargs).validate()
        recipe = self.out/"missing.json"
        recipe.write_text('{"image":"absent.png"}')
        with self.assertRaises(FileNotFoundError):
            render(recipe,self.out/"absent.svg")
        with self.assertRaises(ValueError):
            fit_box((1,10000), Recipe("too thin"))


if __name__ == "__main__":
    unittest.main()
