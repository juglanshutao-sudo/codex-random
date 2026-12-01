import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from growth import MOLDS, Settings, evolution, perimeter, touches_itself
from press import DEFAULT, INKS, history, recipe, render

SVG = "{http://www.w3.org/2000/svg}"
HERE = Path(__file__).resolve().parent


def strict_crossings(p):
    """Brute-force orientation oracle, independent of the solver's broad phase."""
    q = np.roll(p, -1, axis=0)

    def side(a, b, c):
        u, v = b-a, c-a
        return u[..., 0]*v[..., 1] - u[..., 1]*v[..., 0]

    count = 0
    for i in range(len(p)-2):
        last = len(p)-1 if i == 0 else len(p)
        c, d = p[i+2:last], q[i+2:last]
        a, b = p[i], q[i]
        count += np.count_nonzero((side(a,b,c)*side(a,b,d) < 0) &
                                  (side(c,d,a)*side(c,d,b) < 0))
    return int(count)


class MechanicsTests(unittest.TestCase):
    def test_seed_and_parameter_control(self):
        moments = [0, 180, 300]
        a = evolution(Settings(), moments)
        replay = evolution(Settings(), [300])[300]
        np.testing.assert_array_equal(a[300], replay)
        other = evolution(Settings(seed=732), [0])[0]
        self.assertFalse(np.allclose(a[0], other))
        slow = evolution(Settings(rate=.002), [300])[300]
        self.assertGreater(perimeter(a[300]), perimeter(slow)*1.2)
        self.assertGreater(len(a[300]), len(a[0])*2)

    def test_extremes_are_finite_closed_and_inside(self):
        for cfg in [Settings(731,.008,6,"capsule"), Settings(5,.008,16,"round"),
                    Settings(0,.002,6,"oval"), Settings(4294967295,.008,6,"capsule")]:
            with self.subTest(cfg=cfg):
                for t, p in evolution(cfg,[0,300,600]).items():
                    self.assertTrue(np.isfinite(p).all())
                    self.assertTrue((np.linalg.norm(p/MOLDS[cfg.mold],axis=1) <= 1+1e-12).all())
                    self.assertEqual(strict_crossings(p), 0, t)
                    self.assertGreater(np.linalg.norm(p[0]-p[-1]), 1e-8)

    def test_crossing_and_touch_are_detected(self):
        square = np.array([[0.,0],[2,0],[2,2],[0,2]])
        self.assertFalse(touches_itself(square))
        self.assertTrue(touches_itself(square[[0,2,1,3]]))
        pent = np.array([[0.,0],[2,0],[2,2],[1,0],[0,2]])
        self.assertTrue(touches_itself(pent))


class EditionTests(unittest.TestCase):
    def test_two_films_recompose_art_coordinates(self):
        imgs, _ = render(dict(DEFAULT, moments=[0,19]))
        for i,t in enumerate((0,19), 1):
            plate = ET.fromstring(imgs[f"plate-{i:02}.svg"])
            plate_paths = [(a.get("data-step"),a.get("d"),a.get("stroke-width"))
                           for a in plate.iter(SVG+"path") if a.get("data-step") is not None]
            joined = []
            registers = []
            for layer in ("key","edge"):
                film = ET.fromstring(imgs[f"film-{i:02}-{layer}.svg"])
                self.assertEqual(film.get("viewBox"),plate.get("viewBox"))
                self.assertEqual(film.get("width"),"148mm")
                self.assertIsNone(film.find(SVG+"rect"))
                group = film.find(f"{SVG}g[@id='image']")
                self.assertIn(group.get("transform"),[g.get("transform") for g in plate.iter(SVG+"g")])
                registers.append(ET.tostring(film.find(f"{SVG}g[@id='register']")))
                joined.extend((p.get("data-step"),p.get("d"),p.get("stroke-width"))
                              for p in group.iter(SVG+"path"))
            self.assertEqual(joined,plate_paths)
            self.assertEqual(registers[0],registers[1])
            self.assertEqual([int(p[0]) for p in joined],history(t))
            self.assertTrue(all(p[1].endswith(" Z") for p in joined))

    def test_invalid_parameters(self):
        errors = (("rate",float("nan")), ("rate",.12), ("seed",True), ("seed",-1),
                  ("mold",[]), ("ink","x"), ("title"," "), ("title","x\n"),
                  ("moments",[0,0]), ("moments",[3,2]), ("moments",[601]))
        for key,val in errors:
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                recipe(dict(DEFAULT, **{key:val}))

    def test_wide_title_and_nocturne(self):
        title = "W"*28
        imgs, _ = render(dict(DEFAULT,ink="nocturne",title=title,moments=[0]))
        for name in ("plate-01.svg","proof.svg"):
            node=ET.fromstring(imgs[name])
            width=int(node.get("viewBox").split()[2])
            heading=next(a for a in node.iter(SVG+"text") if a.text==title)
            self.assertLess(float(heading.get("font-size"))*len(title)*1.20,width-72)
            self.assertEqual(next(node.iter(SVG+"path")).get("stroke"),INKS["nocturne"][1])

    def test_actual_cli_replay_and_protection(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            def run(out,*args):
                return subprocess.run([sys.executable,"-B",str(HERE/"press.py"),str(out),*args],
                                      capture_output=True)
            first = run(base/"a","--seed","17","--moments","0","21","--title","Sea & Salt")
            self.assertEqual(first.returncode,0,first.stderr)
            self.assertEqual(run(base/"b","--recipe",str(base/"a"/"recipe.json")).returncode,0)
            for f in (base/"a").iterdir():
                self.assertEqual(f.read_bytes(),(base/"b"/f.name).read_bytes())
            manifest = json.loads((base/"a"/"manifest.json").read_text())
            for name,h in manifest["sha256"].items():
                self.assertEqual(hashlib.sha256((base/"a"/name).read_bytes()).hexdigest(),h)
            self.assertEqual(run(base/"a").returncode,2)
            self.assertEqual(run(base/"bad","--moments","10","9").returncode,2)
            self.assertFalse((base/"bad").exists())


if __name__ == "__main__":
    unittest.main()
