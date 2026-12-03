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

    def test_reject_non_svx_tokens_before_normalizing(self):
        for token in ('1_2','1e1','１２'):
            with self.subTest(token=token), self.assertRaisesRegex(SurveyError,'行 2'):
                check('a b 2 90 0\nb a '+token+' 270 0')
        with self.assertRaisesRegex(SurveyError,'行 2'):
            check('a k 2 90 0\nK a 2 270 0')
        self.assertAlmostEqual(parse('a b +.5 +90. +.0')[0].length,.5)

    def test_local_error_survives_127_clean_rings(self):
        rows = ['a b 1 0 0','a b 1.1 0 0']
        for i in range(127):
            rows.extend([f'a c{i} 2 90 0']*2)
        g=check('\n'.join(rows))[0]
        self.assertLess(g['rms_m'],.01)
        self.assertEqual(g['status'],'review')
        self.assertAlmostEqual(g['peak_explained_m'],.1/math.sqrt(2))
        self.assertEqual([c['line'] for c in g['candidates'] if c['rank']==1],[1,2])
        rows[1]=rows[0]
        self.assertEqual(check('\n'.join(rows))[0]['status'],'below_threshold')

    def test_parallel_legs_and_no_loop(self):
        a,c=check('A B 2 90 0\nb a 2 270 0\nc d 3 0 12')
        self.assertEqual(a['status'],'below_threshold')
        self.assertEqual(c['status'],'no_loop')
        self.assertEqual(len(c['bridges']),1)
        self.assertEqual(len(a['cycles']),1)

    def test_two_systems_one_station_and_source_order(self):
        source = (ROOT/'examples'/'junction.svx').read_text()
        g=check(source)[0]
        self.assertEqual([s['first_group_lines'] for s in g['systems']],[[3],[9,10,11]])
        self.assertEqual([s['status'] for s in g['systems']],['review','review'])
        self.assertEqual([s['cycles'] for s in g['systems']],[['C1','C2'],['C3']])
        by_line={c['line']:c for c in g['candidates']}
        self.assertAlmostEqual(by_line[3]['after_sse_m2'],1/3)
        self.assertAlmostEqual(by_line[9]['after_sse_m2'],128)
        self.assertAlmostEqual(by_line[9]['system_after_sse_m2'],0)
        self.assertEqual(by_line[9]['cycle_signature'],[3])
        rows=[s.raw for s in parse(source)]
        other=check('\n'.join(rows[::-1]))[0]
        for v in other['candidates']:
            old=next(k for k in g['candidates'] if k['raw']==v['raw'])
            self.assertEqual(old['system_rank'],v['system_rank'])
            self.assertAlmostEqual(old['system_after_sse_m2'],v['system_after_sse_m2'])

    def test_system_limit_applies_locally(self):
        rows=['a b 2 0 0']*130
        with self.assertRaisesRegex(SurveyError,'环系超过 128'):
            check('\n'.join(rows))
        rows = [f'a c{i} 2 90 0' for i in range(260) for _ in range(2)]
        g=check('\n'.join(rows))[0]
        self.assertEqual((len(g['systems']),g['independent_cycles']),(260,260))
        self.assertEqual(g['status'],'below_threshold')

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
