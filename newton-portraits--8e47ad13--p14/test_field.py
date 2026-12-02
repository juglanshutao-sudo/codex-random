import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from field import Edition, field, samples
from print_edition import make, trace_panel

HERE=Path(__file__).resolve().parent


class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ed=Edition.load(HERE/"edition.json")

    def test_initial_roots_and_last_step(self):
        r=np.array([-1+0j,0j,1+0j])
        ids,ns,_=field(r,r,1,1e-8)
        np.testing.assert_array_equal(ids,[0,1,2])
        np.testing.assert_array_equal(ns,0)
        p,steps,_=field(np.array([1.001+0j,1j]),r,1,1e-5)
        np.testing.assert_array_equal(p,[2,-1])
        self.assertEqual(steps[0],1)

    def test_pole_does_not_acquire_color(self):
        r=np.array([1+0j,-.5+.5j*np.sqrt(3),-.5-.5j*np.sqrt(3)])
        self.assertEqual(field([0],r,100,1e-7)[0][0],-1)

    def test_conjugating_orbit_reverses_turn(self):
        z=np.array([.7+.8j,-1+.5j,.2-1.5j])
        r=self.ed.at(0)
        ids,n,angle=field(z,r,40,1e-7)
        ids2,n2,angle2=field(z.conj(),r.conj(),40,1e-7)
        np.testing.assert_array_equal(ids,ids2)
        np.testing.assert_array_equal(n,n2)
        np.testing.assert_allclose(angle,-angle2,atol=1e-9)
        self.assertTrue(np.all(abs(angle)>.1))

    def test_end_positions_and_classification(self):
        r=self.ed.at(0)
        np.testing.assert_array_equal(self.ed.at(1),r[[1,0,2]])
        for t in np.linspace(0,1,13):
            self.assertAlmostEqual(abs(self.ed.at(t)[0]-self.ed.at(t)[1]),abs(r[0]-r[1]))
            self.assertEqual(self.ed.at(t)[2],r[2])
        grid=samples(48,self.ed.half_window)
        a,n,turn=field(grid,r,23,1e-6)
        b,n2,turn2=field(grid,self.ed.at(1),23,1e-6)
        np.testing.assert_array_equal(np.choose(a+1,[-1,1,0,2]),b)
        np.testing.assert_array_equal(n,n2)
        np.testing.assert_allclose(turn,turn2)

    def test_printed_orbit_against_expanded_polynomial(self):
        import cmath
        z0 = -.55+.85j
        for t in (0,.5,1):
            data,_ = trace_panel(self.ed,t,z0)
            path = [complex(*xy) for xy in data["points"]]
            poly = np.poly(self.ed.at(t))
            derivative = np.polyder(poly)
            for a,b in zip(path,path[1:]):
                expected = a - np.polyval(poly,a)/np.polyval(derivative,a)
                self.assertAlmostEqual(abs(b-expected),0,places=12)
            r = self.ed.at(t)["ABC".index(data["root"])]
            self.assertLessEqual(abs(path[-1]-r),self.ed.tolerance)
            turn = sum(cmath.phase((b-r)/(a-r)) for a,b in zip(path,path[1:-1]))
            self.assertAlmostEqual(turn,data["angle_rad"],places=10)
            self.assertEqual(data["updates"],len(path)-1)
        at_root,_ = trace_panel(self.ed,0,self.ed.roots[0])
        self.assertEqual((at_root["updates"],at_root["angle_rad"]),(0,0))

    def test_grid_orientation(self):
        g=samples(2,1)
        np.testing.assert_array_equal(g,[[-.5+.5j,.5+.5j],[-.5-.5j,.5-.5j]])

    def test_input_and_output(self):
        spec=json.loads((HERE/"edition.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            for change in ({"steps":0},{"inks":["#bad"]},{"roots":[[-1,0],[1,0],[0,-1]]}):
                f=tmp/"bad.json"
                f.write_text(json.dumps(dict(spec,**change)))
                with self.assertRaises(ValueError):
                    Edition.load(f)
            make(tmp,self.ed,40)
            info=json.loads((tmp/"counts.json").read_text())
            for k,p in enumerate(info["plates"],1):
                mask=Image.open(tmp/f"mask-{k}.png")
                self.assertEqual(sum(np.array(mask,dtype=bool).ravel()),p["unresolved"])
                self.assertEqual(sum(p["roots"])+p["unresolved"],1600)
                self.assertEqual(sum(p[key] for key in ("cw","ccw","neutral")),sum(p["roots"]))
                with Image.open(tmp/f"plate-{k}.png") as plate:
                    self.assertEqual(plate.size,(40,40))
            self.assertIn("Mask III",(tmp/"index.html").read_text())


if __name__=="__main__":
    unittest.main()
