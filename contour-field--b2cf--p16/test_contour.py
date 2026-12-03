import json
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from geometry import Edge,roots01,row_crossings,winding
from shape import Shape
from sampling import encode,bilinear,write_asset,read_asset,coverage
from contour import bake
from reference import polygons,line_arrays,polygon_dist,windings


def polygon(*pts):
    return [['M',*pts[0]],*(['L',*pt] for pt in pts[1:]),['Z']]


def rectangle(x,y,X,Y,reverse=False):
    pts = [(x,y),(X,y),(X,Y),(x,Y)]
    return polygon(*(pts[::-1] if reverse else pts))


def rect_distance(z,a,b):
    dx,dy = max(a-z.real,0,z.real-b),max(a-z.imag,0,z.imag-b)
    if dx or dy:
        return -math.hypot(dx,dy)
    return min(z.real-a,b-z.real,z.imag-a,b-z.imag)


class Mechanism(unittest.TestCase):
    def test_analytic_frame_and_reversal(self):
        for reverse in (False,True):
            shape = Shape({'contours':[rectangle(0,0,20,20,reverse),rectangle(5,5,15,15,not reverse)]})
            for x in [-3,0,1,5,8,15,17,24]:
                for y in [-2,0,3,5,10,15,19,20,23]:
                    z=complex(x,y)
                    self.assertAlmostEqual(shape.signed(z),min(rect_distance(z,0,20),-rect_distance(z,5,15)),places=10)

    def test_winding_masks_internal_seams(self):
        d = json.loads(Path('examples/nested.json').read_text())
        nonzero, odd = Shape(d), Shape(d,'evenodd')
        self.assertEqual(nonzero.active,[0])
        self.assertEqual(nonzero.signed(10+10j),10)
        self.assertEqual(nonzero.signed(5+10j),5)
        self.assertEqual(odd.active,[0,1])
        self.assertEqual(odd.signed(10+10j),-5)
        self.assertEqual(odd.signed(5+10j),0)

    def test_triple_double_root_and_endpoints(self):
        for coeff,expected in [([-.125,.75,-1.5,1],[.5]),([-.032,.36,-1.2,1],[.2,.8])]:
            roots=roots01(coeff)
            for t in expected:
                self.assertLess(min(abs(r-t) for r in roots),1e-9)
        arc=Edge.quad(-1+1j,-1j,1+1j)
        for z,d in [(.5j,.5),(1j,math.sqrt(.75)),(5j,math.sqrt(17)),(2+1j,1)]:
            self.assertAlmostEqual(arc.distance(z),d,places=12)
        self.assertEqual(Edge.line(1j,1j).distance(3+5j),5.)

    def test_tangent_cardinal_rays(self):
        ring=[['M',-2,0],['Q',-2,2,0,2],['Q',2,2,2,0],['Q',2,-2,0,-2],['Q',-2,-2,-2,0],['Z']]
        s=Shape({'contours':[ring]})
        for y in (-2,2):
            self.assertEqual(winding(row_crossings(s.edges,y),-3),0)
        self.assertAlmostEqual(s.signed(0j),2.)
        self.assertAlmostEqual(s.signed(2j),0.)
        # Tangent in the interior of an individual quadratic edge.
        curve=Edge.quad(-1+1j,-1j,1+1j)
        self.assertEqual(sum(i for _,i in curve.crossings(0)),0)
        self.assertEqual(curve.crossings(1),[])

    def test_collinear_quadratic_and_tiny_turn(self):
        doc={'contours':[[['M',0,0],['Q',.25,0,2,0],['L',2,2],['L',0,2],['Z']]]}
        self.assertAlmostEqual(Shape(doc).signed(1+1j),1)
        e=Edge.quad(0,1+1e-11j,2)
        self.assertAlmostEqual(e.distance(1+1j),1-5e-12,places=12)

    def test_topology_diagnostics(self):
        a=rectangle(0,0,4,4)
        for contours in [[polygon((0,0),(5,5),(0,4),(4,0))],[a,rectangle(2,2,6,6)],
                         [a,rectangle(4,2,6,6)],[a,rectangle(0,0,4,4)],
                         [[['M',0,0],['Q',1,3,2,0],['L',0,0],['Z']],rectangle(0,1,3,3)]]:
            with self.assertRaises(ValueError):
                Shape({'contours':contours})
        # Two joined quadratic arcs trace disjoint intervals of the same parabola.
        s=Shape({'contours':[[['M',-2,4],['Q',-1,0,0,0],['Q',1,0,2,4],['Z']]]})
        self.assertGreater(s.signed(2j),0)
        for d in [{}, {'contours':[[]]}, {'contours':[a],'fill':'other'},
                  {'contours':[[['M',0,0],['Q',4,0,1,0],['Z']]]}]:
            with self.assertRaises(ValueError):
                Shape(d)

    def test_reference_samples(self):
        d=json.loads(Path('examples/keel.json').read_text())
        s=Shape(d)
        ss,ee=line_arrays(polygons(d))
        bound=max(abs(e.a) for e in s.edges)/(4*256**2)
        for y in [10.5,16,40,65.1,93]:
            for x in [21,42,54,71,74,82.2]:
                z=complex(x,y)
                ref=polygon_dist(z,ss,ee)*(1 if windings(ss,ee,y,x)%2 else -1)
                self.assertLessEqual(abs(s.signed(z)-ref),bound+1e-8)

    def test_roundtrip_quantization_and_invalid_meta(self):
        view=[-2,-3,4]
        tex=encode(np.linspace(-3,3,16).reshape(4,4),2)
        for j in range(4):
            for i in range(4):
                self.assertAlmostEqual(bilinear(tex,view,2,-2+i+.5,1-j-.5),(tex[j,i]/255-.5)*4)
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            shape=Shape({'contours':[rectangle(0,0,1,1)]})
            write_asset(out,shape,view,2,tex)
            arr,v,b=read_asset(out/'field.json')
            np.testing.assert_array_equal(tex,arr)
            self.assertEqual(v,view)
            self.assertEqual(b,2)
            Image.new('RGB',(4,4)).save(out/'field.png')
            with self.assertRaises(ValueError):
                read_asset(out/'field.json')

    def test_normal_file_workflow(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            bake(Path('examples/nested.json'),out,16,2,3,'evenodd',[18,32])
            tex,view,band=read_asset(out/'field.json')
            image=np.asarray(Image.open(out/'rebuilt-18.png'))
            np.testing.assert_array_equal(np.rint(coverage(tex,view,band,18)*255),image)
            self.assertEqual(image[9,9],0)
            summary=json.loads((out/'metrics.json').read_text())
            self.assertEqual([r['display_size'] for r in summary['coverage']],[18,32])


if __name__=='__main__':
    unittest.main()
