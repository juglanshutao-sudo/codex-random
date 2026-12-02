import copy
import json
import unittest
from pathlib import Path
from tools.compile import compile_book, ManuscriptError, render_text
ROOT = Path(__file__).resolve().parents[1]
class MirrorTests(unittest.TestCase):
    def setUp(self):
        self.source=json.loads((ROOT/'data/book.json').read_text())
        self.compiled=compile_book(self.source)
    def test_complete_golden(self):
        self.assertEqual(render_text(self.compiled), (ROOT/'evidence/readings.txt').read_text())
    def test_ids_remain_distinct_and_involutive(self):
        for poem in self.compiled:
            front,back=([t['id'] for row in side for t in row['tokens']] for side in poem['readings'])
            self.assertEqual(front, back[::-1])
            self.assertEqual(len(front),len(set(front)))
        self.assertEqual([t['id'] for t in self.compiled[1]['readings'][1][3]['tokens']], ['4.3','4.2','4.1'])
    def test_examples(self):
        self.assertEqual(self.compiled[0]['readings'][1][-1]['row'],1)
        self.assertEqual([t['text'] for t in self.compiled[1]['readings'][1][-1]['tokens']],['我','教','母亲'])
    def test_invalid_mutations(self):
        for field, value in [('rows',[['词组']]*4),('hinge',True),('hinge',700),('ends',[['新增词文']*7, ['。']*7]),('id','../x'),('voices',['仅有一面'])]:
            bad=copy.deepcopy(self.source)
            bad[0][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ManuscriptError):
                compile_book(bad)
        bad=copy.deepcopy(self.source)
        bad[1]['rows'][3][2]='别的词'
        with self.assertRaisesRegex(ManuscriptError,'中央行'):
            compile_book(bad)
        with self.assertRaisesRegex(ManuscriptError,'id 重复'):
            compile_book(self.source+self.source)

    def test_compiled_browser_book_is_current(self):
        shipped=(ROOT/'book.js').read_text()
        self.assertTrue(shipped.startswith('window.MIRROR_BOOK = '))
        self.assertEqual(json.loads(shipped.removeprefix('window.MIRROR_BOOK = ').removesuffix(';\n')), self.compiled)

    def test_punctuation_belongs_in_ends(self):
        for symbol in ["?", "!", "：", "、", "…", "¿"]:
            bad = copy.deepcopy(self.source)
            bad[0]["rows"][0][0] += symbol
            with self.subTest(symbol=symbol), self.assertRaisesRegex(ManuscriptError, "含标点"):
                compile_book(bad)
