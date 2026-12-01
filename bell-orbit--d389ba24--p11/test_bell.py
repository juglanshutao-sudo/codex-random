import csv
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from bell import build, compile_score, duration

BASE=Path(__file__).resolve().parent
def sample():
    return json.loads((BASE/'examples/threshold.json').read_text())

class BellTest(unittest.TestCase):
    def test_hand_example(self):
        d=sample()
        d.update(tonic=60,scale=[0,2,4,5,7,9,11],triad=[0,4,7])
        d['motifs']={'a':[[0,1],[1,1],[2,1]]}
        d['sections']=[{'name':'A','motif':'a'}]
        d['voices']=d['voices'][:2]
        for pos,expected in [(1,[64,64,67]),(-1,[55,60,60]),(2,[67,67,72]),(-2,[52,55,55])]:
            d['voices'][1]['positions']=[pos]
            self.assertEqual([e[2] for e in compile_score(d)[0][1]],expected)

    def test_retrograde_and_rests(self):
        d=sample()
        d['sections']=[d['sections'][0],d['sections'][-1]]
        notes,sections,end=compile_score(d)
        self.assertEqual(sections[1][0],3840)
        first=[e for e in notes[0] if e[4]==1]
        last=[e for e in notes[0] if e[4]==2]
        self.assertEqual([(e[0],e[1],e[2]) for e in last],[(end-e[0]-e[1],e[1],e[2]) for e in reversed(first)])

    def test_impossible_rank(self):
        d=sample()
        d['voices'][1]['range']=[48,49]
        with self.assertRaisesRegex(ValueError,'rank'):
            compile_score(d)

    def test_tick_precision(self):
        self.assertEqual(duration('1/3'),160)
        for x in ('1/7','0',0.125,True):
            with self.assertRaises(ValueError):
                duration(x)

    def test_new_bundle_only(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'piece'
            build(BASE/'examples/threshold.json',out)
            with self.assertRaises(ValueError):
                build(BASE/'examples/threshold.json',out)
            self.assertEqual((out/'score.mid').read_bytes(),(BASE/'demo/threshold/score.mid').read_bytes())

    @unittest.skipUnless(shutil.which('java'),'requires Java 17+ source launcher')
    def test_external_midi_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'piece'
            build(BASE/'examples/threshold.json',out)
            result=subprocess.check_output(['java',str(BASE/'verify/MidiWitness.java'),str(out/'score.mid')],text=True).splitlines()
            self.assertEqual(result[0],'PPQ 480 tracks 4 ticks 15360')
            names=[v['name'] for v in sample()['voices']]
            with (out/'events.csv').open() as f:
                rows=list(csv.DictReader(f))
            expected=[(names.index(r['track'])+1,*[int(r[k]) for k in ['start_tick','duration_ticks','pitch','velocity']]) for r in rows]
            self.assertEqual([tuple(map(int,r.split())) for r in result[1:]],expected)
