import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from witness import analyze, parse, SurveyError

ROOT = Path(__file__).resolve().parent
BOOK = ROOT / 'examples' / 'lantern.svx'


def check(source, threshold=.01):
    return analyze(source.encode(), 'memory.svx', threshold)['components']


class FieldTest(unittest.TestCase):
    def setUp(self):
        self.data = BOOK.read_bytes()
        self.view = analyze(self.data,BOOK.name,.01)

    def test_two_loops_and_bridge(self):
        a,x = self.view['components']
        self.assertEqual((a['legs'],a['independent_cycles']),(6,2))
        self.assertEqual([b['line'] for b in a['bridges']],[11])
        self.assertEqual([b['line'] for b in a['candidates'] if b['rank']==1],[6])
        self.assertAlmostEqual(a['rms_m'],8)
        self.assertAlmostEqual(a['candidates'][0]['delta_enu_m'][0],16)
        self.assertLess(a['candidates'][0]['after_sse_m2'],1e-18)
        self.assertAlmostEqual(a['candidates'][1]['after_sse_m2'],256/3)
        self.assertEqual([v['rank'] for v in x['candidates']],[1]*3)
        self.assertAlmostEqual(x['cycles'][0]['enu_m'][2],.8)
        self.assertAlmostEqual(x['cycles'][0]['misclosure_m'],1)

    def test_certificates_close_as_station_walks(self):
        shots={s.line:s for s in parse(self.data.decode())}
        for g in self.view['components']:
            for c in g['cycles']:
                walk=[]
                vector=[0,0,0]
                for line in c['signed_lines']:
                    s=shots[abs(line)]
                    walk.append((s.start,s.end) if line>0 else (s.end,s.start))
                    for axis in range(3):
                        vector[axis]+=math.copysign(1,line)*s.enu[axis]
                self.assertTrue(all(pair[1]==walk[(i+1)%len(walk)][0] for i,pair in enumerate(walk)))
                self.assertLess(math.dist(vector,c['enu_m']),1e-12)

    def test_basis_invariance_and_physical_deletion(self):
        a=self.view['components'][0]
        lines=[s.raw for s in parse(self.data.decode())[:6]]
        def scores(records):
            g=check('\n'.join(records))[0]
            return {s['raw']:s['after_sse_m2'] for s in g['candidates']}
        for order in (lines[::-1],lines[2:]+lines[:2]):
            other=scores(order)
            for v in a['candidates']:
                self.assertAlmostEqual(other[v['raw']],v['after_sse_m2'])
        for v in a['candidates']:
            g=check('\n'.join(row for row in lines if row!=v['raw']))[0]
            self.assertAlmostEqual(v['after_sse_m2'],g['sse_m2'])

    def test_support_and_units(self):
        row=parse('*data normal to from clino tape compass\n*units tape feet\n'
                  '*units compass clino grads\nP O 0 10 100')[0]
        self.assertEqual((row.start,row.end),('o','p'))
        self.assertLess(math.dist(row.enu,(3.048,0,0)),1e-10)
        for bad in ['*include survey','*data diving from to tape compass depth','*units tape grads',
                    'a b nan 100 0','a b -1 100 0','a b 1 100 91','a - 1 90 0']:
            with self.subTest(bad=bad), self.assertRaisesRegex(SurveyError,'行 2'):
                check('a b 1 0 0\n'+bad)

    def test_parallel_legs_and_no_loop(self):
        a,c=check('A B 2 90 0\nb a 2 270 0\nc d 3 0 12')
        self.assertEqual(a['status'],'below_threshold')
        self.assertEqual(c['status'],'no_loop')
        self.assertEqual(len(c['bridges']),1)
        self.assertEqual(len(a['cycles']),1)

    def test_cli_output_and_source_digest(self):
        p=subprocess.run([sys.executable,str(ROOT/'witness.py'),str(BOOK),'--format','json'],
                         capture_output=True,check=True)
        self.assertEqual(json.loads(p.stdout)['sha256'],hashlib.sha256(self.data).hexdigest())
        self.assertEqual(BOOK.read_bytes(),self.data)
        p=subprocess.run([sys.executable,str(ROOT/'witness.py'),str(ROOT/'examples'/'unsupported.svx')],
                         capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stdout,b'')
        self.assertIn('行 3'.encode(),p.stderr)


if __name__=='__main__':
    unittest.main()
