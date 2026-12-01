import importlib.util
import unittest

class PaperTests(unittest.TestCase):
    def test_printed_gameplay_matches_seed_and_trace(self):
        self.assertIsNotNone(importlib.util.find_spec("paper"), "A4 generator missing")
        import paper
        import floe
        import fitz
        lake = floe.generate(17)
        with fitz.open(stream=paper.build([17], route=lake.certificate),filetype="pdf") as doc:
            self.assertEqual(len(doc), 1)
            p=doc[0]
            self.assertAlmostEqual(p.rect.width,595,delta=1)
            text = ''.join(p.get_text().split())
            self.assertIn('FL1/17', text)
            self.assertIn(lake.certificate, text)
            self.assertIn('回营成功', text)
            self.assertIn(str(floe.replay(lake,lake.certificate)[-1].score)+'分',text)

    def test_bundle(self):
        self.assertIsNotNone(importlib.util.find_spec("paper"), "A4 generator missing")
        import paper
        import fitz
        with fitz.open(stream=paper.build([9,5],tutorial=True),filetype='pdf') as doc:
            self.assertEqual(len(doc),3)
            for i, term in enumerate(['冰湖测线','FL1/9','FL1/5']):
                self.assertIn(term,''.join(doc[i].get_text().split()))

    def test_outcomes_use_distinct_settlement_text(self):
        import fitz
        import paper
        for route, heading, food, total in [
            ('EABCGFE','返航核算','回营余粮','17分'),
            ('EABCDHL','终局记录','最后余粮','0分'),
            ('EAB','途中记录','当前余粮','待结算'),
        ]:
            with self.subTest(route=route), fitz.open(stream=paper.build([9],route=route), filetype='pdf') as doc:
                text=''.join(doc[0].get_text().split())
                for word in (heading,food,total):
                    self.assertIn(word,text)
                if route != 'EABCGFE':
                    self.assertNotIn('=',text)
                    self.assertNotIn('回营余粮',text)
