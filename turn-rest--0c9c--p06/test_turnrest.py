"""Run from the project directory with python -m unittest -v."""
import itertools
import json
from fractions import Fraction as F
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from planner import metrics, paginate
from score import ScoreError, read_score
from turnrest import plan

ROOT = Path(__file__).resolve().parent
LANTERN = ROOT / 'examples/lantern.musicxml'
SCHUMANN = ROOT / 'examples/schumann.mxl'


class Rehearsal(unittest.TestCase):
    def test_polyphony_ties_and_clock(self):
        data, xml = plan(LANTERN,6,F('1.5'),'single',F(96))
        edges = data['boundaries']
        self.assertEqual(edges[1]['seconds'],0)
        self.assertIn('跨小节延音',edges[1]['reason'])
        self.assertEqual(edges[6]['exact_seconds'],'17/14') # 60/84 + 60/120
        self.assertEqual(edges[9]['exact_seconds'],'3/2')
        self.assertEqual(data['result']['sizes'],[4,6,2])
        self.assertEqual(data['result']['trouble'],0)
        self.assertEqual(data['fixed_fill']['trouble'],1)
        bars = ET.fromstring(xml).findall('part/measure')
        self.assertEqual([b.get('number') for b in bars if b.find('print[@new-page="yes"]') is not None],['5','11'])
        self.assertEqual([ET.tostring(n).strip() for b in bars for n in b.findall('note')],
                         [ET.tostring(n).strip() for n in ET.parse(LANTERN).iter('note')])

    def test_mxl_instrumental_part(self):
        d,_ = plan(SCHUMANN,8,F('1.5'),'book',F(96))
        self.assertEqual((d['measures'],d['duration_s'],d['tempo']), (25,97,[dict(quarter='0',qpm='60')]))
        self.assertEqual(d['pages'][0]['first_label'],'0')
        self.assertTrue(any('反复' in w for w in d['warnings']))
        self.assertEqual([p['action'] for p in d['pages']],['turn','spread','turn','end'])
        self.assertEqual(sum(e['status']=='fits' for e in d['boundaries']),0)

    def test_short_score(self):
        d,_ = plan(LANTERN,12,F(1),'single',F(96))
        self.assertEqual(d['result']['turns'],0)
        self.assertEqual(d['result']['trouble'],0)

    def test_offset_uses_sound_attribute(self):
        r = ET.parse(LANTERN).getroot()
        m = r.find('part/measure')
        e = ET.fromstring('<direction><direction-type><words>fast</words></direction-type><offset sound="yes">2</offset><sound tempo="120"/></direction>')
        m.insert(2,e)
        b,clk,_ = read_score(r,F(96))
        self.assertEqual(clk.seconds(b[0].end),F(17,7))
        e.find('offset').set('sound','no')
        with self.assertRaisesRegex(ScoreError,'冲突'):
            read_score(r,F(96))

    def test_optimizer_against_every_partition(self):
        rng = random.Random(1764)
        for n in range(2,10):
            readiness = [F(rng.randrange(0,9),4) for _ in range(n-1)]
            edges = [dict(status=('review' if i%5==2 else 'fits' if s>=1 else 'short'), seconds=s) for i,s in enumerate(readiness)]
            for cap, mode in itertools.product((1,3,5),('single','book')):
                observed = paginate(n,edges,F(1),cap,mode)
                options = []
                for mask in range(1<<(n-1)):
                    cuts = [0]+[i for i in range(1,n) if mask & (1<<(i-1))]+[n]
                    sizes = [b-a for a,b in zip(cuts,cuts[1:])]
                    if max(sizes)<=cap:
                        options.append(metrics(sizes,edges,F(1),cap,mode))
                self.assertEqual(metrics(observed,edges,F(1),cap,mode),min(options))

    def test_recover_bad_input_then_preserve_existing_plan(self):
        with tempfile.TemporaryDirectory() as td:
            bad, out = Path(td)/'bad.xml', Path(td)/'output'
            bad.write_text('<score>')
            cmd = [sys.executable,str(ROOT/'turnrest.py')]
            def invoke(score):
                return subprocess.run(cmd+[str(score),'--out',str(out)],capture_output=True,text=True)
            failure = invoke(bad)
            self.assertEqual(failure.returncode,2)
            self.assertNotIn('Traceback',failure.stderr)
            self.assertFalse(out.exists())
            self.assertEqual(invoke(LANTERN).returncode,0)
            before=(out/'plan.json').read_bytes()
            self.assertEqual(invoke(SCHUMANN).returncode,2)
            self.assertEqual(before,(out/'plan.json').read_bytes())
            self.assertEqual(json.loads(before)['measures'],12)


if __name__ == '__main__':
    unittest.main()
