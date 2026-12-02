import copy
import json
import math
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from foundry import artwork, path_data, proof, silhouette, validate


def document(pts=((25, 25), (75, 25)), **kwargs):
    stroke = {"name":"test", "width":20,"angle":0,"ending":"cut","points":[list(p) for p in pts]}
    stroke.update(kwargs)
    return {"version":1,"ink":"#112233","title":"Test & proof","size":[100,100],"strokes":[stroke]}


class TestImpressions(unittest.TestCase):
    def test_directional_contact(self):
        flat = silhouette(document()).GetArea()
        broad = silhouette(document(angle=90)).GetArea()
        self.assertAlmostEqual(flat, (50+20)*2.4)
        self.assertAlmostEqual(broad, (50+2.4)*20)

    def test_reverse_and_retrace_do_not_double_ink(self):
        pts = [(25,25),(75,25),(75,70),(25,25)]
        a = silhouette(document(pts))
        doc = document(pts+pts[::-1])
        doc["strokes"].append(copy.deepcopy(doc["strokes"][0]))
        doubled = silhouette(doc)
        self.assertAlmostEqual(a.GetArea(),doubled.GetArea())
        self.assertTrue(doubled.IsValid())

    def test_counter_and_one_filled_path(self):
        doc = document([(20,20),(80,20),(80,80),(20,80),(20,20)],width=8)
        shape = silhouette(doc)
        self.assertEqual(shape.GetGeometryCount(),2)
        path = ET.fromstring(artwork(doc,shape)).find("{*}path")
        self.assertEqual(path.get("fill-rule"),"evenodd")
        self.assertEqual(path.get("d").count("Z"),2)
        ET.fromstring(proof(doc,shape))

    def test_both_tapers_on_two_sparse_points(self):
        doc = document(ending="both")
        shape = silhouette(doc)
        x0, x1, _, _ = shape.GetEnvelope()
        self.assertEqual((x0,x1),(25,75))
        self.assertGreater(shape.GetArea(),0)
        self.assertLess(shape.GetArea(),silhouette(document()).GetArea())

    def test_cut_edge_measures_only_visible_ink(self):
        for p in [(0,0),(100,0),(100,100),(0,100)]:
            shape = silhouette(document([p]))
            self.assertAlmostEqual(shape.GetArea(),12)
            lo,hi,bot,top = shape.GetEnvelope()
            self.assertTrue(0<=lo<=hi<=100 and 0<=bot<=top<=100)

    def test_numerically_coincident_stations(self):
        for pts in [[(0,0),(100,0),(.0001,0),(.000100000000001,0)],
                    [(0,0),(5e-324,0)],[(4,4),(4,4)]]:
            shape = silhouette(document(pts,ending="both"))
            self.assertTrue(shape.IsValid())
            self.assertGreater(shape.GetArea(),0)

    def test_empty_source_and_invalid_input(self):
        doc = document()
        doc["strokes"]=[]
        shape = silhouette(doc)
        self.assertEqual(path_data(shape),"")
        self.assertEqual(shape.GetArea(),0)
        for field,value in [('width',float('nan')),('angle',91),('points',[]),('points',[[True,0]]),('ending','round')]:
            bad = document()
            bad["strokes"][0][field]=value
            with self.assertRaises(ValueError):
                validate(bad)

    def test_sample(self):
        doc = json.loads((ROOT/'examples/folio.json').read_text())
        shape = silhouette(doc)
        self.assertTrue(shape.IsValid())
        self.assertGreater(shape.GetArea(),6000)
        self.assertIn("Folio",artwork(doc,shape))
        self.assertEqual(artwork(doc,shape),artwork(doc,silhouette(doc)))


if __name__ == "__main__":
    unittest.main()
