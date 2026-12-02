import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from paper import signed_area, unfold

HERE = Path(__file__).resolve().parents[1]


def model(folds, punches):
    return unfold({'folds':folds,'punches':punches})


class PaperTests(unittest.TestCase):
    def test_two_perpendicular_folds_put_four_diamonds_at_known_positions(self):
        _, pieces = model([[180,0],[-90,0]],[['diamond',30,20,4,2,0]])
        centers = {(round(sum(x for x,y in p['source'])/4),
                    round(sum(y for x,y in p['source'])/4)) for p in pieces}
        self.assertEqual(centers,{(30,20),(-30,20),(30,-20),(-30,-20)})
        self.assertTrue(all(abs(abs(signed_area(p['source']))-4)<1e-7 for p in pieces))

    def test_diagonal_crease_punch_has_two_half_diamonds(self):
        _, pieces = model([[135,0]],[['diamond',33,33,8,8,0]])
        self.assertEqual(len(pieces),2)
        for item in pieces:
            self.assertAlmostEqual(item['fraction'],.5)
        self.assertAlmostEqual(sum(abs(signed_area(p['source'])) for p in pieces),32)

    def test_outside_center_can_clip_only_the_tip(self):
        _, pieces = model([],[['diamond',101,0,4,8,0],['diamond',102,0,4,8,0]])
        self.assertEqual(len(pieces),1)
        self.assertAlmostEqual(pieces[0]['fraction'],1/8)
        self.assertAlmostEqual(abs(signed_area(pieces[0]['source'])),2)

    def test_offset_oblique_sheet_partitions_and_replays(self):
        folds = [[160,13],[-83,-5],[125,7.3],[49,24]]
        stages,pieces = model(folds,[['oval',18,18,19,8,-58]])
        self.assertTrue(pieces)
        for faces in stages:
            self.assertAlmostEqual(sum(abs(signed_area(f.poly)) for f in faces),40000,7)
        for p in pieces:
            for source,folded in zip(p['source'],p['folded']):
                x,y=source
                self.assertLessEqual(max(abs(x),abs(y)),100.000001)
                for angle,d in folds:
                    nx,ny=math.cos(math.radians(angle)),math.sin(math.radians(angle))
                    dist=max(0,x*nx+y*ny-d)
                    x,y=x-2*dist*nx,y-2*dist*ny
                self.assertAlmostEqual(x,folded[0],places=7)
                self.assertAlmostEqual(y,folded[1],places=7)

    def test_cli_reproducible_and_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'proof'
            cmd=[sys.executable,str(HERE/'press.py'),str(HERE/'scores/moth-hour.json'),str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            snapshot={p.name:p.read_bytes() for p in out.iterdir()}
            self.assertEqual(ET.fromstring(snapshot['print.svg']).tag,'{http://www.w3.org/2000/svg}svg')
            data=json.loads(snapshot['trace.json'])
            self.assertEqual(len(data['fragments']),256)
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(snapshot,{p.name:p.read_bytes() for p in out.iterdir()})

    def test_bad_score_has_nonzero_exit_and_no_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'bad.json'
            file.write_text('{"title": "broken"}')
            out=Path(tmp)/'out'
            p=subprocess.run([sys.executable,str(HERE/'press.py'),str(file),str(out)],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertFalse(out.exists())

    def test_uneven_edition_witness_exposes_clipped_fractions(self):
        data=json.loads((HERE/'editions/tidal-comb/trace.json').read_text())
        hits=[p for p in data['fragments'] if p['punch']==14]
        self.assertEqual(sorted(round(p['fraction']*100,1) for p in hits),[20.6,68.6,100,100,100,100])
        witness=ET.parse(HERE/'editions/tidal-comb/witness.svg')
        labels=list(witness.getroot().itertext())
        self.assertIn('6 HIT  /  2 PARTIAL',labels)
        self.assertIn('20.6%',labels)
        self.assertIn('68.6%',labels)

    def test_follow_a_miss_and_invalid_follow_preserves_edition(self):
        with tempfile.TemporaryDirectory() as tmp:
            score=json.loads((HERE/'scores/moth-hour.json').read_text())
            score['punches'].append(['oval',990,990,2,2,0])
            file=Path(tmp)/'score.json'
            file.write_text(json.dumps(score))
            out=Path(tmp)/'out'
            cmd=[sys.executable,str(HERE/'press.py'),str(file),str(out),'--follow']
            subprocess.run(cmd+['17'],check=True,capture_output=True)
            original=(out/'witness.svg').read_bytes()
            self.assertIn(b'The die missed every layer.',original)
            p=subprocess.run(cmd+['18'],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual((out/'witness.svg').read_bytes(),original)
