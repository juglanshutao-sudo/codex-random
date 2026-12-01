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

    def test_repeat_follows_physical_order(self):
        center=[-8,8]
        raw=dict(name='four arms',hoop_mm=[40,40],threads=[dict(name='ink',hex='#123456',
                 paths=[[center,tip] for tip in [[-11,8],[-8,9],[-3,8],[-8,1]]])])
        plan=compile_plan(raw,10)
        seen=set()
        for c in plan['commands']:
            if c['op']=='STITCH':
                self.assertEqual(c['repeat'],c['edge'] in seen)
                seen.add(c['edge'])
        self.assertEqual(plan['runs'][0]['repeat_mm'],4)

    def test_start_closed_loop_at_closest_vertex(self):
        raw=dict(name='closed',hoop_mm=[60,60],threads=[dict(name='ink',hex='#123456',
                 paths=[[[-18,-16],[-1,-2],[-16,18],[-18,-16]]])])
        plan=compile_plan(raw,3)
        self.assertEqual(plan['runs'][0]['start_mm'],[-1,-2])
        self.assertEqual(plan['runs'][0]['repeat_mm'],0)

    def test_orientation_dp_against_enumeration(self):
        from itertools import product
        from route import orient_sequence
        points=[[(4,3),(8,10)],[(3,6),(12,4),(14,14),(3,6)],[(4,11),(10,4)]]
        trails=[[(a,b,'edge',False,1) for a,b in zip(pts,pts[1:])] for pts in points]
        output=orient_sequence(trails)
        choices=[[(a[0],a[-1]),(a[-1],a[0])] if a[0]!=a[-1] else [(x,x) for x in a[:-1]] for a in points]
        def cost(pairs):
            return sum(math.dist(a,b) for a,b in zip([(0,0)]+[r[1] for r in pairs],[r[0] for r in pairs]))
        self.assertAlmostEqual(cost([(p[0][0],p[-1][1]) for p in output]),min(cost(opts) for opts in product(*choices)))

    def test_dst_native_directions_and_header(self):
        from dst import motion,encode
        from pyembroidery.DstReader import decode_dx,decode_dy
        for dx in range(-121,122):
            for dy in range(-121,122):
                word=motion(dx,dy,False)
                self.assertEqual((decode_dx(*word),decode_dy(*word)),(dx,dy))
        raw=dict(name='one quadrant',hoop_mm=[40,40],threads=[dict(name='ink',hex='#123456',paths=[[[5,6],[7,8]]])])
        encoded=encode(compile_plan(raw,2))
        header=encoded[:512].split(b'\x1a')[0].decode().strip().split('\r')
        fields=dict(v.split(':',1) for v in header if v)
        self.assertEqual([int(fields[k]) for k in ('+X','-X','+Y','-Y')],[70,0,0,80])
        self.assertEqual(int(fields['ST']),(len(encoded)-512)//3-1)

    def test_machine_file(self):
        from verify_dst import readback
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            write_files(self.plan,out)
            result=readback(out)
            self.assertEqual(result['drops'],sum(r['needle_drops'] for r in self.plan['runs']))
            self.assertEqual(result['colors'],len(self.plan['threads'])-1)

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
