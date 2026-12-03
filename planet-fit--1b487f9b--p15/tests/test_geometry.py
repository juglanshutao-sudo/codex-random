import itertools
import json
import math
import unittest
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as ET
from planet import evaluate, parse, candidates
from drawing import svg

class Geometry(unittest.TestCase):
    def test_equal_spacing(self):
        for n,phase,clear in [(3,True,True),(5,False,True),(7,True,False)]:
            x = evaluate(24,18,60,1,[F(i,n) for i in range(n)])
            self.assertEqual((x['coaxial'],x['phase'],x['clear']),(True,phase,clear))
            self.assertAlmostEqual(x['worst']['tip_gap_mm'],42*math.sin(math.pi/n)-20)

    def test_rotation_and_both_meshes(self):
        # Different odd/even tooth counts; independently evaluate the contact rays.
        for s,p in itertools.product([17,24],[17,18]):
            r=s+2*p
            for offset in (F(0),F(17,61)):
                angles=[(F(i,7)+offset)%1 for i in range(5)]
                x=evaluate(s,p,r,1,angles)
                ts=F(x['sun_orientation'])
                tr=F(x['ring_orientation'])
                for a,h in zip(angles,x['holes']):
                    tp=F(h['planet_orientation'])
                    self.assertEqual((s*(a-ts)+p*(a+F(1,2)-tp))%1,F(1,2))
                    residual=(r*(a-tr)-p*(a-tp)-F(1,2))%1
                    self.assertEqual(residual,((s+r)*(a-angles[0]))%1)
                    self.assertEqual(str(residual),h['ring_residue'])

    def test_clearance_and_tangent(self):
        for u, state in [(F(1,6),'相切'),(F(1,6)-F(1,99999),'重叠'),(F(1,6)+F(1,99999),'分离')]:
            x=evaluate(22,18,58,.01,[F(0),u])
            self.assertEqual(x['worst']['state'],state)
        x=evaluate(24,18,60,2,[F(99,100),F(1,100)])
        self.assertAlmostEqual(x['worst']['axis_mm'],84*math.sin(math.pi/50))
        self.assertFalse(x['clear'])

    def test_single_and_invalid(self):
        self.assertTrue(evaluate(24,18,60,1,[F(0)])['pass_all'])
        doc=json.loads(Path("examples/three.json").read_text())
        for key,value in [('sun',True),('planet',0),('holes',[]),('holes',['a/b']),('holes',['1/0']),('module_mm',float('nan'))]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                parse({**doc,key:value})
        self.assertFalse(evaluate(*parse({**doc,'ring':59}))['coaxial'])
        x=evaluate(*parse({**doc,'holes':['-1/6','5/6']}))
        self.assertEqual(x['worst']['tip_gap_mm'],-20)

    def test_candidates_all_and_only_valid_positions(self):
        doc=json.loads(Path("examples/drift.json").read_text())
        for idx in (1,2,3):
            s,p,r,m,angles=parse(doc)
            choices,_=candidates(s,p,r,m,angles,idx)
            anchor=angles[1 if idx==1 else 0]
            expected=set()
            for k in range(s+r):
                trial=angles.copy()
                trial[idx-1]=(anchor+F(k,s+r))%1
                if evaluate(s,p,r,m,trial)['pass_all']:
                    expected.add(str(trial[idx-1]))
            self.assertEqual({c['turn'] for c in choices},expected)
        doc['holes']=['1/999983','0']
        choices,_=candidates(*parse(doc),2)
        for c in choices:
            self.assertTrue(evaluate(*parse({**doc,'holes':[doc['holes'][0],c['turn']]}))['pass_all'])

    def test_svg_physical_page(self):
        x=evaluate(*parse(json.loads(Path("examples/drift.json").read_text())))
        root=ET.fromstring(svg(x))
        self.assertEqual((root.get("width"),root.get("height")),("297mm","210mm"))
        self.assertIn("1/2",list(root.itertext()))

    def test_review_ring_smaller_or_equal(self):
        for r in (12,18):
            x=evaluate(24,18,r,1,[F(0),F(1,2)])
            self.assertIsNone(x['ring_mesh_radius_mm'])
            self.assertEqual(x['ring_pitch_difference_mm'],(r-18)/2)
            self.assertFalse(x['pass_all'])
            self.assertIn('无法内啮合',svg(x))

    def test_review_all_fixed_conflicts(self):
        choices,note=candidates(24,18,60,1,[F(0),F(1,100),F(1,2)],3)
        self.assertEqual(choices,[])
        for evidence in ('固定孔 1–2','21/25','-18.6807481','重叠'):
            self.assertIn(evidence,note)

    def test_review_drawing_move(self):
        args=parse(json.loads(Path("examples/drift.json").read_text()))
        x=evaluate(*args)
        choices,note=candidates(*args,3)
        x["replacement"]=dict(hole=3,note=note,choices=choices)
        output=svg(x)
        for evidence in ('13/21','53/84','-1/168','+13.793'):
            self.assertIn(evidence,output)

    def test_layout_best_vs_exhaustive_pair_distances(self):
        from planet import balanced_layout
        for s,p in ((3,3),(4,3),(5,4)):
            r=s+2*p
            g=s+r
            a=(s+p)/2
            points=[(a*math.cos(2*math.pi*k/g),a*math.sin(2*math.pi*k/g)) for k in range(g)]
            for n in range(2,6):
                oracle=max(min(math.dist(points[i],points[j])-(p+2)
                               for i,j in itertools.combinations((0,)+others,2))
                           for others in itertools.combinations(range(1,g),n-1))
                result=balanced_layout(s,p,r,1,F(19,37),n)
                self.assertAlmostEqual(oracle,result["layout"]["best_min_gap_mm"])
                self.assertEqual(result["pass_all"],oracle>1e-10)
                self.assertEqual(result["holes"][0]["turn"],"19/37")
                self.assertEqual(sum(result["layout"]["interval_ticks"]),g)
                self.assertTrue(result["phase"])

    def test_capacity_and_impossibility(self):
        from planet import balanced_layout
        for n in range(1,13):
            result=balanced_layout(24,18,60,1,F(0),n)
            self.assertEqual(result["layout"]["capacity"],6)
            self.assertEqual(result["pass_all"],n<=6)
        self.assertIsNone(balanced_layout(24,18,60,1,F(0),1)["layout"]["max_min_ticks"])
        with self.assertRaises(ValueError):
            balanced_layout(24,18,59,1,F(0),3)
