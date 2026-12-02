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
