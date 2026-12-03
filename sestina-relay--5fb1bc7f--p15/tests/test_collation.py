import copy
import json
from pathlib import Path
import unittest

from src import relay as r
from src.collation import collate, html_edition, text_edition

EX = Path(__file__).resolve().parents[1]/'examples'
def read(name):
    return json.loads((EX/name).read_text(encoding='utf-8'))


class Collation(unittest.TestCase):
    def setUp(self):
        self.initial = r.merge(read('baseline.json'), [read('kit.json'),read('nell.json')])
        self.accepted = read('edition/session.json')

    def test_pending_never_leaks_unaccepted_text(self):
        result = collate(self.initial, 'word.A')
        self.assertIsNone(result['plan'][-1]['value'])
        rows = {v['field']:v for v in result['rows']}
        self.assertEqual(rows['I.1']['status'],'诗行待决')
        self.assertIsNone(rows['I.1']['versions'][-1]['value'])
        self.assertEqual(rows['II.2']['status'],'方案待决')
        right_nell = rows['II.2']['versions'][2]
        self.assertFalse(right_nell['submitted'])
        self.assertEqual(right_nell['value'],'')
        self.assertIn('未交此格',text_edition(result))

    def test_all_profile_paths_and_effective_context(self):
        data = collate(self.accepted,'word.A')
        self.assertEqual(len(data['rows']),9)
        current = [x['field'] for x in data['rows'] if x['versions'][-1]['links']]
        self.assertEqual(current, ['I.1','II.2','III.4','IV.5','V.3','VI.6','VII.3'])
        row = next(x for x in data['rows'] if x['field']=='II.2')
        self.assertEqual([v['field'] for v in row['context']],['II.1','II.3'])
        self.assertEqual(row['versions'][-1]['decision']['editor'],'Kit Vale')
        self.assertEqual(row['versions'][-1]['decision']['mode'],'edit')
        branch = row['versions'][1]
        self.assertEqual((branch['author'],branch['links'][0]['word']),('Kit Vale','horn'))
        self.assertEqual([x['field'] for x in collate(self.accepted,'envoi.profile')['rows']],
                         ['VII.1','VII.2','VII.3'])
        r.decide(self.accepted,'envoi.profile','Ed','author','Kit Vale')
        new = {x['field']:x for x in collate(self.accepted,'word.A')['rows']}
        self.assertEqual(new['VII.1']['versions'][-1]['links'][0]['role'],'行内')
        self.assertEqual(new['VII.3']['status'],'仅异稿关联')
        self.assertEqual(new['VII.1']['status'],'待修')

    def test_explicit_empty_versus_inherited_empty_and_html_escaping(self):
        self.initial['packets'][1]['entries']['II.2'] = ''
        result = collate(self.initial,'word.A')
        row = next(x for x in result['rows'] if x['field']=='II.2')
        self.assertTrue(row['versions'][2]['submitted'])
        self.assertEqual(row['versions'][2]['value'],'')
        self.accepted['base']['title'] = '<example & sample>'
        html = html_edition(collate(self.accepted, 'word.B'))
        self.assertIn('&lt;example &amp; sample&gt;',html)
        self.assertNotIn('<example & sample>', html)
        self.assertIn('VII.1',html)

    def test_before_after_exact_diagnostics_and_read_only_archive(self):
        snap = copy.deepcopy(self.accepted)
        intermediate = copy.deepcopy(self.accepted)
        intermediate['history'] = intermediate['history'][:-3]
        for s, expected in [(intermediate,['II.2','IV.5','VI.6']),(self.accepted,[])]:
            rows = collate(s,'word.A')['rows']
            self.assertEqual([x['field'] for x in rows if x['status']=='待修'],expected)
            self.assertTrue(all(x['issues'] for x in rows if x['status']=='待修'))
        self.assertEqual(snap,self.accepted)
