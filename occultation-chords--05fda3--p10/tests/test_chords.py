import copy
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from chords import assess, load_event, point, roots, run, write_envelope

BASE=Path(__file__).resolve().parents[1]
RAW=json.loads((BASE/'examples/mirror.json').read_text())

class ChordTests(unittest.TestCase):
    def setUp(self):
        self.grid,self.s,self.epoch=load_event(copy.deepcopy(RAW))

    def test_shared_clock_across_midnight(self):
        self.assertEqual(self.s[0]['obs'],[-4,4])
        self.assertEqual(point(self.s[0],self.s[0]['obs'][0]),[-4,0])

    def test_roots_mirror_and_tangent(self):
        for y in (-3,3):
            self.assertEqual(roots(self.s[0],(0,y,5,5,0)),(-4,4))
        self.assertIsNone(roots(self.s[0],(0,5,5,5,0)))

    def test_rotated_oblique(self):
        s=dict(p=(1,2),v=(0,2))
        t0,t1=roots(s,(1,4,6,2,90))
        self.assertAlmostEqual(t0,-2)
        self.assertAlmostEqual(t1,4)
        s=dict(p=(0,0),v=(1,1))
        t0,t1=roots(s,(0,0,6,2,45))
        self.assertAlmostEqual(t1,6/2**.5)
        self.assertAlmostEqual(t0,-t1)

    def test_gap_and_detection_equality(self):
        self.assertEqual(assess(self.s[2],(0,-3,5,5,0)),'')
        self.assertIn('frame 2',assess(self.s[1],(0,3,5,5,0)))

    def test_no_summing_subthreshold_frames(self):
        st=self.s[1].copy()
        st.update(frames=[(-.3,-.05),(.05,.3)],ends=[-.05,.3])
        self.assertEqual(assess(st,(0,3,5,5,0)),'')

    def test_invalid_frame_order_and_model(self):
        for key,val in [('live_s',[[2,1]]),('live_s',[[0,2],[1,3]]),('detect_s',0),('relative_km_s',[0,0]),('fg_km',[float('nan'),2])]:
            bad=copy.deepcopy(RAW);bad['stations'][1][key]=val
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                load_event(bad)
        bad=copy.deepcopy(RAW);bad['grid']['b']=[6]
        with self.assertRaises(ValueError):load_event(bad)

    def test_end_to_end_and_empty_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp);report=run(RAW,dest)
            self.assertEqual(report['allowed'],1)
            self.assertEqual(report['leave_one_site_out']['North'],2)
            self.assertIn('frame 2',(dest/'screen.tsv').read_text())
            self.assertIn('<svg',(dest/'chords.svg').read_text())
            impossible=copy.deepcopy(RAW);impossible['stations'][0]['clock_add_s']=50
            report=run(impossible,dest)
            self.assertIsNone(report['bounds'])
            self.assertIsNone(report['negative_exclusions']['North']['fraction'])
            self.assertEqual(len((dest/'envelope.tsv').read_text().splitlines()),1)

    def test_support_union_two_disconnected_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'h.tsv';poly=write_envelope([(0,3,5,5,0),(0,-3,5,5,0)],p)
            self.assertEqual(poly[0],poly[-1])
            with p.open() as f: rows=list(csv.DictReader(f,delimiter='\t'))
            self.assertEqual(len(rows),72)
            self.assertAlmostEqual(float(rows[18]['outer_support_km']),8)

if __name__=='__main__':unittest.main()
