import tempfile
import unittest
from pathlib import Path
from fontTools.ttLib import TTFont
import markseat as m

FONT=Path(__file__).parent/'examples/NotoSans-Regular.ttf'

class MarkTests(unittest.TestCase):
    def setUp(self):
        self.font=TTFont(FONT)

    def tearDown(self):
        self.font.close()

    def test_latin_and_private_use_alias_workflow(self):
        from alias_check import run
        result=run()
        self.assertEqual(result['verified']['placed'],[323,537])

    def test_calibrated_demo_roundtrip(self):
        from review_demo import run
        with tempfile.TemporaryDirectory(dir=FONT.parent.parent) as d:
            result=run(Path(d)/'session')
            self.assertEqual(result['overlapping_groups'],0)
            self.assertEqual(result['queue'][0],'J')
            self.assertEqual(result['verified']['J']['placed'],[137,714])
            report=m.read(Path(d)/'session/training/priority-heldout-summary.json')
            self.assertEqual(report['lower_priority']['above_tolerance'],9)
            self.assertEqual(report['review_first']['above_tolerance'],24)

    def test_calibration_thresholds_and_empty_bin(self):
        import triage
        model={'refs':[{'X':[0.0],'split_group':'x'}]}
        policy,raw=triage.calibrate(model,[],1000,.05)
        decision=triage.decision(policy,.05,[1],'glyph')
        self.assertEqual(decision['band'],'medium')
        self.assertTrue(decision['review_first'])
        self.assertIn('few calibration groups',decision['reasons'])
        self.assertIn('outside training feature range',decision['reasons'])
        for t in [0,float('nan'),float('inf'),-1]:
            with self.assertRaises(ValueError):
                triage.calibrate(model,[],1000,t)

    def test_real_source_anchor(self):
        info=m.mark_table(self.font)
        self.assertEqual(info['class'],1)
        self.assertEqual(info['bases']['q'],[308,536])
        self.assertEqual(info['mark_anchor'],[-272,536])

    def test_shape_closure(self):
        rows=m.shape(FONT,'q\u0301')
        self.assertEqual([(r['advance'],r['dx'],r['dy']) for r in rows],[(615,0,0),(0,-35,0)])

    def test_composite_and_unknown(self):
        for glyph in ['Aacute','missing-glyph']:
            with self.assertRaises(ValueError):
                m.describe(self.font,glyph)

    def test_fea_rejects_bad_coordinates(self):
        for xy in ([4.5,0],[0,40000],[True,2],['12',3],[1]):
            with self.assertRaises(ValueError):
                m.coords(xy)

    def test_export_reopens_matches_frozen_font_and_skips_j(self):
        run=FONT.parent.parent/'evidence/run'
        with tempfile.TemporaryDirectory(dir=FONT.parent.parent) as d:
            out=Path(d)/'verified'
            checks=m.publish(run/'workfont.ttf',run/'review/proposal.json',run/'decisions.json',out)
            self.assertEqual(set(checks),{'q','F'})
            self.assertEqual(checks['q']['placed'],[323,537])
            self.assertEqual(m.digest(out/'proof.ttf'),m.digest(run/'final/proof.ttf'))
            with self.assertRaisesRegex(ValueError,'new output directory'):
                m.publish(run/'workfont.ttf',run/'review/proposal.json',run/'decisions.json',out)

    def test_cross_font_model_rejected(self):
        run=FONT.parent.parent/'evidence/run'
        with tempfile.TemporaryDirectory(dir=FONT.parent.parent) as d:
            out=Path(d)/'rejected'
            with self.assertRaisesRegex(ValueError,'fingerprint'):
                m.suggest(FONT,run/'training/model.json.gz',['q'],out)
            self.assertFalse(out.exists())

if __name__=='__main__':
    unittest.main()
