"""Finite-domain checks for the Poincaré chamber and vector editions."""
import cmath
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from geometry import chamber, key, placement, reflect, sector_ball, tile_ball, to_origin
from probe import distance
from render import EDITIONS, plate


def turned(vertices, angle, flip):
    turn = cmath.exp(1j*angle)
    return tuple(turn*(z.conjugate() if flip else z) for z in vertices)


class MirrorTests(unittest.TestCase):
    def test_angles_and_involutions(self):
        for p in range(7,11):
            for q in (3,4):
                vertices = chamber(p,q)
                for i,order in enumerate((p,2,q)):
                    o,a,b = (vertices[(i+k)%3] for k in range(3))
                    angle = abs(cmath.phase(to_origin(a,o)/to_origin(b,o)))
                    self.assertAlmostEqual(angle, math.pi/order, places=11)
                    self.assertAlmostEqual(abs(reflect(reflect(o,a,b),a,b)-o),0,places=11)
                    self.assertAlmostEqual(abs(reflect(a,a,b)-a),0,places=11)
                    self.assertAlmostEqual(abs(reflect(b,a,b)-b),0,places=11)

    def test_coxeter_relation(self):
        # Two successive face reflections form a 2π/n rotation at a vertex.
        for p,q in ((7,3),(8,4),(10,4)):
            vertices = chamber(p,q)
            for i,n in enumerate((p,2,q)):
                o,a,b=(vertices[(i+k)%3] for k in range(3))
                z=initial=.12-.07j
                for j in range(n):
                    z=reflect(reflect(z,o,a),o,b)
                    if j+1<n:
                        self.assertGreater(abs(z-initial),.001)
                self.assertLess(abs(z-initial),1e-11)

    def test_sector_is_full_ball_restriction(self):
        # Independent comparison against unrestricted BFS. At wedge walls
        # the whole reflected chamber lies on exactly one side of the mirror.
        for p,q in ((7,4),(8,3),(9,3),(10,4)):
            direct={key(t.vertices):t.depth for t in tile_ball(p,q,12)
                    if 0 < cmath.phase(sum(t.vertices)) < math.pi/p}
            reduced={key(t.vertices):t.depth for t in sector_ball(p,q,12)}
            self.assertEqual(reduced, direct)

    def test_max_depth_and_symmetry_orbits(self):
        for p,q in ((7,3),(7,4),(8,3),(9,3),(10,4)):
            base=chamber(p,q)
            expected=distance(base[1],base[2])
            tiles=list(sector_ball(p,q,18))
            seen=set()
            for t in tiles:
                self.assertLess(max(map(abs,t.vertices)),1)
                self.assertAlmostEqual(distance(*t.vertices[1:]),expected,places=7)
                self.assertLess(max(abs(placement(t)(a)-b) for a,b in zip(base,t.vertices)),1e-7)
                for k in range(p):
                    for flip in (False,True):
                        code=key(turned(t.vertices,2*k*math.pi/p,flip))
                        self.assertNotIn(code,seen)
                        seen.add(code)

    def test_export(self):
        for name in EDITIONS:
            for d in (0,9):
                doc=plate(name,depth=d)
                self.assertEqual(doc,plate(name,depth=d))
                root=ET.fromstring(doc)
                self.assertIn('panes',root.find('{*}desc').text)
                self.assertNotIn('nan', doc.lower())
                self.assertNotIn('infinity',doc.lower())
                self.assertNotEqual(doc,plate(name,depth=d+1))


class RecipeTests(unittest.TestCase):
    def test_shipped_recipes(self):
        root = Path(__file__).parent
        with TemporaryDirectory() as folder:
            output = Path(folder)/'replayed.svg'
            for name in EDITIONS:
                original = root/'editions'/(name+'.svg')
                result = subprocess.run([sys.executable,str(root/'render.py'),'--from-plate',
                                        str(original),'-o',str(output)],capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(output.read_bytes(),original.read_bytes())

    def test_fork_and_invalid_recipe(self):
        root = Path(__file__).parent
        with TemporaryDirectory() as folder:
            output = Path(folder)/'fork.svg'
            original = root/'editions'/'lauds.svg'
            command = [sys.executable,str(root/'render.py'),'--from-plate',str(original),
                       '--depth','0','-o',str(output)]
            subprocess.run(command,check=True,capture_output=True)
            self.assertEqual(output.read_text(),plate('lauds',depth=0))
            broken = Path(folder)/'bad.svg'
            broken.write_text(output.read_text().replace('"depth":0','"depth":51'))
            command[3] = str(broken)
            command[-1] = str(Path(folder)/'unexpected.svg')
            result = subprocess.run(command,capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn(b'invalid depth',result.stderr)
            self.assertFalse(Path(command[-1]).exists())


if __name__ == '__main__':
    unittest.main()
