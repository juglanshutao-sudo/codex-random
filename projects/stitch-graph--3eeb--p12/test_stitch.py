import csv
import json
import math
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from stitch import compile_plan, drawing, subdivide, write_files


class JobTest(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads(Path('examples/shorebird.json').read_text())
        self.plan=compile_plan(self.raw,2.5)

    def test_geometry(self):
        _,_,layers=drawing(self.raw)
        originals={d['id']:(a,b) for _,_,g in layers for a,b,d in g.edges(data=True)}
        seen=Counter()
        pos=(0,0)
        previous=None
        for c in self.plan['commands']:
            dest=(round(c['x_mm']*10),round(c['y_mm']*10))
            if c['op']=='STITCH':
                self.assertGreater(math.dist(pos,dest),0)
                self.assertLessEqual(math.dist(pos,dest),25)
                a,b=originals[c['edge']]
                vx,vy=b[0]-a[0],b[1]-a[1]
                # <= sqrt(0.5^2 + 0.5^2) native units due to grid rounding.
                self.assertLessEqual(abs(vx*(dest[1]-a[1])-vy*(dest[0]-a[0]))/math.hypot(vx,vy),.708)
                key=(c['edge'],c['repeat'],c['run'])
                if key!=previous:
                    self.assertIn(pos,(a,b))
                    if not c['repeat']:
                        seen[c['edge']]+=1
                previous=key
            else:
                previous=None
            pos=dest
        self.assertEqual(seen,Counter(originals.keys()))

    def test_grid(self):
        for lim in (5,13,25,60,100):
            for end in [(1,0),(17,19),(-133,12),(-50,-7),(300,400)]:
                pts=subdivide((0,0),end,lim)
                self.assertEqual(pts[-1],end)
                self.assertTrue(all(0<math.dist(a,b)<=lim for a,b in zip([(0,0)]+pts,pts)))

    def test_reopen(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            write_files(self.plan,out)
            self.assertEqual(json.loads((out/'plan.json').read_text()),self.plan)
            with (out/'needle.csv').open() as src:
                rows=list(csv.DictReader(src))
            self.assertEqual(len(rows),len(self.plan['commands']))
            self.assertEqual([row['op'] for row in rows],[c['op'] for c in self.plan['commands']])
            self.assertTrue((out/'index.html').stat().st_size>5000)

    def test_invalid(self):
        for coord in ([0,45.1],[0.02,1],[0,True],[0,float('nan')]):
            self.raw['threads'][0]['paths'][0][0]=coord
            with self.assertRaises(ValueError):
                compile_plan(self.raw,2)
        with self.assertRaises(ValueError):
            compile_plan({},.1)
