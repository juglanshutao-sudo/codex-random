import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import fitz
import numpy as np
from scipy.io import wavfile

from foley import publish
from planner import ScoreError, solve
from printscore import render_pdf

ROOT=Path(__file__).parent


def read(name):
    return json.loads((ROOT/'scores'/(name+'.json')).read_text())


def replay(score, rows, travel):
    """Time-slice occupancy and consecutive hand journeys, independent of planner search."""
    assert len(rows) == len(score['cues'])
    assert {r['id'] for r in rows} == {c['id'] for c in score['cues']}
    props=score['props']
    for r in rows:
        c=next(c for c in score['cues'] if c['id']==r['id'])
        p=props[r['prop']]
        assert c['prop'] == r['prop'] and c['window'][0] <= r['hit'] <= c['window'][1]
        assert r['hand'] in {'L':['L'],'R':['R'],'either':['L','R'],'both':['LR']}[c['hand']]
        assert 0<=r['take']==r['hit']-p['setup'] and r['stop']==r['hit']+c['duration']
        assert r['free']==r['stop']+p['release']<=score['length']
    for t in range(0,score['length'],250):
        busy=[r for r in rows if r['take']<=t<r['free']]
        for resource in ('L','R'):
            assert sum(resource in r['hand'] for r in busy)<=1
        assert len({r['prop'] for r in busy})==len(busy)
    for hand in ('L','R'):
        part=sorted((r for r in rows if hand in r['hand']),key=lambda r:r['take'])
        for a,b in zip(part,part[1:]):
            p,q=props[a['prop']],props[b['prop']]
            cells=abs(p['x']-q['x'])+abs(p['y']-q['y'])
            assert a['free']+cells*travel<=b['take']


def mini_oracle(score, travel):
    options=[]
    for c in score['cues']:
        p=score['props'][c['prop']]
        hands={'L':['L'],'R':['R'],'both':['LR'],'either':['L','R']}[c['hand']]
        opts=[]
        for t in range(c['window'][0],c['window'][1]+1,250):
            for h in hands:
                opts.append(dict(id=c['id'],prop=c['prop'],hand=h,take=t-p['setup'],hit=t,stop=t+c['duration'],
                                 free=t+c['duration']+p['release']))
        options.append(opts)
    for rs in itertools.product(*options):
        try:
            replay(score,rs,travel)
            return True
        except AssertionError:
            pass
    return False


class Planner(unittest.TestCase):
    def test_original_and_room_to_reach(self):
        for name,travel,expected in [('night',0,30250),('seated',250,30750)]:
            s=read(name)
            result=solve(s)
            self.assertEqual(result['status'],'feasible')
            replay(s,result['schedule'],travel)
            bell=next(r for r in result['schedule'] if r['id']=='10')
            self.assertEqual(bell['hit'],expected)
            self.assertIn(expected,result['rehearsal']['fixed_neighbour_windows']['10']['playable'])

    def test_certificates_and_search_limit(self):
        for name,core in [('pinned',['09','10']),('third-hand',['01','04','10'])]:
            s=read(name); cert=solve(s)['certificate']
            self.assertEqual(cert['cues'],core)
            self.assertEqual(cert['required_hands'],3)
            self.assertEqual(cert['available_hands'],2)
            self.assertTrue(cert['deletion_minimal'])
            for missing in core:
                sub={**s,'cues':[c for c in s['cues'] if c['id']!=missing]}
                self.assertEqual(solve(sub)['status'],'feasible')
        self.assertEqual(solve(read('night'),budget=0)['status'],'unknown')
        cert=solve(read('tight'),travel=250)['certificate']
        self.assertEqual(cert['closest_travel_pair']['short_by'],250)
        self.assertEqual(cert['pair_failures'],{'occupied':2,'travel':2})

    def test_time_window_changes(self):
        s=read('seated')
        result=solve(s)
        c=result['rehearsal']['fixed_neighbour_windows']['10']
        chosen={r['id']:r for r in result['schedule']}
        possible=[]
        for t in range(c['window'][0],c['window'][1]+1,250):
            b=chosen['10']
            shifted={**b,**{k:b[k]+t-b['hit'] for k in ('take','hit','stop','free')}}
            check=[shifted if r['id']=='10' else r for r in result['schedule']]
            try:
                replay(s,check,250)
                possible.append(t)
            except AssertionError:
                pass
        self.assertEqual(c['playable'],possible)

    def test_miniatures_against_enumeration(self):
        rng=random.Random(1159)
        feasible=0
        for i in range(120):
            s=read('night')
            s['length']=5000; s['sections']=s['sections'][:1]
            cues=s['cues'][:rng.randint(2,4)]
            for c in cues:
                c['prop']=rng.choice(list(s['props']))
                c['hand']=rng.choice(['L','R','both','either'])
                c['target']=rng.randrange(3,14)*250
                c['window']=[c['target'],c['target']+250*rng.randrange(3)]
                c['duration']=rng.choice([250,500,750]); c['strokes']=[0]
            s['cues']=cues
            travel=rng.choice([0,250,500])
            expected=mini_oracle(s,travel)
            feasible+=expected
            self.assertEqual(solve(s,travel=travel)['status']=='feasible',expected,(i,travel))
        self.assertTrue(0<feasible<120)

    def test_score_errors(self):
        s=read('night'); s['cues'][0]['strokes']=[1,2]
        with self.assertRaisesRegex(ScoreError,'begin at 0'):
            solve(s)
        with self.assertRaisesRegex(ScoreError,'travel'):
            solve(read('night'),travel=-250)


class Publication(unittest.TestCase):
    def test_review_print_case(self):
        s=read('night')
        s['cues'][3]['strokes']=[i*33 for i in range(44)]
        s['sections'][0]['direction']='轻轻放下信封。'
        s['cues'][3]['action']='Follow each pulse and keep the rhythm. '*18+'END-GESTURE'
        for t in (54000,55000,59000):
            s['sections'].append(dict(start=t,name='Landmark-'+str(t),direction='Wait, then close the book. '+str(t)))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'score.pdf'
            result=solve(s)
            render_pdf(s,result['schedule'],path,result['rehearsal'])
            with fitz.open(path) as doc:
                text=' '.join(' '.join(p.get_text().split()) for p in doc)
            for token in ('轻轻放下信封。','1.419','Landmark-59000','Wait, then close the book. 59000','END-GESTURE'):
                self.assertIn(token,text)

    def test_interrupted_output_and_existing_edition(self):
        s=read('night'); r=solve(s)
        with TemporaryDirectory() as tmp:
            root=Path(tmp); target=root/'edition'
            target.mkdir(); (target/'rehearsal.wav').write_bytes(b'old sample'); (target/'score.pdf').mkdir()
            with self.assertRaisesRegex(FileExistsError,'already exists'):
                publish(s,r,target)
            self.assertEqual((target/'rehearsal.wav').read_bytes(),b'old sample')
            self.assertTrue((target/'score.pdf').is_dir())
            with patch('render.render_pdf',side_effect=OSError('injected renderer failure')):
                with self.assertRaisesRegex(OSError,'injected'):
                    publish(s,r,root/'new')
            self.assertEqual(set(root.iterdir()),{target})

    def test_cli_failures(self):
        with TemporaryDirectory() as tmp:
            target=Path(tmp)/'never'
            for score, expected in [('pinned',2),('third-hand',2),('missing',1)]:
                p=subprocess.run([sys.executable,'foley.py',f'scores/{score}.json','--out',str(target)],
                                 cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(p.returncode,expected)
                self.assertFalse(target.exists())
                if expected==2:
                    self.assertIn('certificate',json.loads(p.stdout))
                else:
                    self.assertIn('Score error',p.stderr)

    def test_recording_and_motif(self):
        rate, y=wavfile.read(ROOT/'demo'/'rehearsal.wav')
        self.assertEqual(y.shape,(60*rate,2))
        self.assertTrue(10000<abs(y.astype(float)).max()<32767)
        self.assertEqual(np.count_nonzero(y[round(42.5*rate):round(46.75*rate)]),0)
        for hit in (8.5,18.25,46.75):
            for offset in (0,.26,1.02):
                i=round((hit+offset)*rate)
                self.assertGreater(np.max(abs(y[i:i+rate//20])),4000)


if __name__=='__main__':
    unittest.main()
