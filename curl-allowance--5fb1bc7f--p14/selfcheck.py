"""Offline acceptance checks and independent finite-instance oracle."""
import copy
import itertools
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from curl import read_score
from engine import pack
from model import InputError, compile_score

BASE = Path(__file__).resolve().parent
SCORE = read_score(BASE/'examples/tidal-garden.json')


def oracle(needs,stock):
    for allocation in itertools.product(range(len(stock)),repeat=len(needs)):
        if all(sum(n for i,n in zip(allocation,needs) if i==j)<=capacity for j,capacity in enumerate(stock)):
            return True
    return False


class Mechanics(unittest.TestCase):
    def test_independent_placement_oracle(self):
        rng=random.Random(41214); feasible=0
        for _ in range(180):
            stock=[rng.randint(3,12) for _ in range(rng.randint(1,3))]
            needs=[rng.randint(1,10) for _ in range(rng.randint(0,6))]
            result=pack([(f'p{i}',n) for i,n in enumerate(needs)],list(enumerate(stock)))
            expected=oracle(needs,stock);feasible+=expected
            self.assertEqual(result['status']=='packed',expected,(needs,stock,result))
        print(f'  independent exhaustive oracle: 180 cases; {feasible} feasible, {180-feasible} impossible')

    def test_budget_is_undecided(self):
        self.assertEqual(pack(list(enumerate([6,5,3,2,2,2])),[('a',10),('b',10)],1)['status'],'undecided')

    def test_conservation_and_batch(self):
        s=copy.deepcopy(SCORE);s['kits']=2;s['stocks']+= [dict(st,id='B'+st['id']) for st in s['stocks']]
        p=compile_score(s)
        self.assertEqual(p['status'],'packed')
        seen=[]
        colors={x['id']:x['batch'] for x in p['parts']}
        for k,g in p['groups'].items():
            for r in g['stocks']:
                cuts=r['cuts']
                used=sum(c['kerf_end_mm']-c['start_mm'] for c in cuts)
                self.assertEqual(r['remaining']+used+(2*s['trim_each_mm'] if cuts else 0),r['length_mm'])
                self.assertGreaterEqual(r['remaining'],0)
                cursor=s['trim_each_mm']
                for c in cuts:
                    self.assertEqual(c['start_mm'],cursor);cursor=c['kerf_end_mm']
                    self.assertEqual(colors[c['unit'].split('.')[1]],k)
                    seen.append(c['unit'])
        self.assertCountEqual(seen,[f'{i:02}.{part["id"]}' for i in (1,2) for part in s['parts']])

    def test_explicit_uncalibrated_and_short_stock(self):
        u=compile_score(read_score(BASE/'examples/uncalibrated.json'))
        v=next(p for p in u['parts'] if p['id']=='V1')
        self.assertEqual(v['origin'],'assumed')
        self.assertEqual(u['groups']['V']['reason'],'slots')
        self.assertEqual(compile_score(read_score(BASE/'examples/short-stock.json'))['groups']['V']['reason'],'total')

    def test_tight_reference_and_extrapolation(self):
        s=copy.deepcopy(SCORE);p=s['parts'][0];p.update(shape='tight',release=[10,10],glue_mm=0)
        s['batches'][0]['thickness']=[.2,.2]
        r=compile_score(s)['parts'][0]
        self.assertAlmostEqual(r['length_low_mm'],120*math.pi);self.assertAlmostEqual(r['length_high_mm'],120*math.pi)
        s=copy.deepcopy(SCORE);s['parts'][0]['release']=[16,17]
        self.assertTrue(compile_score(s)['parts'][0]['extrapolated'])

    def test_rejected_input(self):
        for change in (
            lambda s:s['parts'][0].update(batch='missing'),lambda s:s['parts'][0].update(id=s['parts'][1]['id']),
            lambda s:s['parts'][0].update(release=[1,4]),lambda s:s['parts'][0].update(x=0),
            lambda s:s['batches'][0].update(thickness=[.2,.1]),lambda s:s['batches'][0].update(color='red'),
            lambda s:s['batches'][0]['calibration'].clear(),lambda s:s['stocks'][0].update(length_mm=-1),
            lambda s:s['batches'][0]['calibration']['loose'].update(date='never'),
            lambda s:s['batches'][0]['calibration']['loose'].update(origin='assumed')):
            s=copy.deepcopy(SCORE);change(s)
            with self.assertRaises(InputError):compile_score(s)

    def test_distinct_batch_same_color(self):
        s=copy.deepcopy(SCORE);s['batches'][1]['color']=s['batches'][0]['color']
        s['stocks']=[r for r in s['stocks'] if r['batch']!='V']
        self.assertEqual(compile_score(s)['groups']['V']['reason'],'longest')

    def test_print_geometry_with_consistent_hashes(self):
        import hashlib
        import shutil
        from curl import reopen
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'kit';shutil.copytree(BASE/'demo',folder)
            svg=folder/'placement.svg';original=svg.read_text()
            raw=folder/'manifest.json';manifest=read_score(raw)
            for old,new,expected in [('width="210mm"','width="595.2756"','毫米单位'),
                                     ('viewBox="0 0','viewBox="0 20','校尺')]:
                text=original.replace(old,new,1);self.assertNotEqual(text,original)
                svg.write_text(text)
                manifest['sha256']['placement.svg']=hashlib.sha256(svg.read_bytes()).hexdigest()
                raw.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(InputError,expected):reopen(folder)

    def test_real_cli_save_print_reopen_errors(self):
        def call(*args,code=0):
            cp=subprocess.run([sys.executable,str(BASE/'curl.py'),*map(str,args)],capture_output=True,text=True)
            self.assertEqual(cp.returncode,code,(cp.stdout,cp.stderr));return cp.stdout+cp.stderr
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);s=d/'score.json';edited=d/'edited.json';out=d/'out'
            call('new',s);call('set',s,'/parts/0/x','53',edited)
            self.assertEqual(read_score(edited)['parts'][0]['x'],53)
            call('export',edited,out);self.assertIn('复开通过',call('reopen',out))
            call('export',edited,out,code=2)
            with (out/'cuts.csv').open('a') as f:f.write('altered')
            self.assertIn('SHA-256',call('reopen',out,code=2))
            call('set',s,'/parts/0/release','[0,1]',d/'bad.json',code=2)
            self.assertFalse((d/'bad.json').exists())
            call('export',BASE/'examples/short-stock.json',d/'short',code=3)
            call('reopen',d/'short',code=3)
            call('check',s,'--limit','1',code=4)


if __name__=='__main__':unittest.main(verbosity=2)
