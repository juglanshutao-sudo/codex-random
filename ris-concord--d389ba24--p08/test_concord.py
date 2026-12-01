import json
from pathlib import Path
import tempfile
import unittest
import concord as c


class ReviewTest(unittest.TestCase):
    def test_round_trip(self):
        rows = c.parse('\ufeffTY  - JOUR\r\nAU  - A\r\nQ9  - Café\r\n  第二行\r\nAU  - B\r\nER  -\r\n')
        self.assertEqual(c.parse(c.serialize(rows)), rows)
        self.assertEqual(rows[0][2], ['Q9', 'Café\n第二行'])

    def test_malformed_records(self):
        for bad in ('TI  - stray', 'TY  - JOUR\nTY  - BOOK', 'TY  - JOUR', 'TY  - JOUR\nER  - bad'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse(bad)

    def test_doi_url_decoding(self):
        self.assertEqual(c.identifier('https://doi.org/10.1000%2FA%28B%29'), '10.1000/a(b)')
        self.assertIsNone(c.identifier('https://example.org/10.1111/abcd'))
        self.assertEqual(c.identifier('doi: 10.1111/X.'), '10.1111/x.')

    def test_no_missing_key(self):
        self.assertIsNone(c.signature([['TI','Hello'],['PY','2021']])[1])
        self.assertEqual(c.signature([['T1','Micro: Pores'],['A1','Wang, L'],['Y1','2022/05']])[1], ('micro pores','wang','2022'))

    def test_no_conflicting_or_transitive_collapse(self):
        rec = {r: [['TY','JOUR'],['DO','10.1111/'+doi]] for r, doi in
               [('L1','a'), ('L2','a'), ('R1','a'), ('R2','b')]}
        choices = dict.fromkeys(['L1:R1','L2:R1','L1:R2','L2:R2'],'merge')
        with self.assertRaisesRegex(ValueError, 'conflicting DOI'):
            c.clusters(rec, choices, choices)
        choices['L2:R2'] = 'separate'
        with self.assertRaisesRegex(ValueError, 'contradictory'):
            c.clusters(rec, choices, choices)

    def test_real_record_export_audit(self):
        here = Path(__file__).parent
        a, b = (here/'examples'/file for file in ('crossref.ris','variant.ris'))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            c.scan(a,b,root/'scan')
            with self.assertRaisesRegex(ValueError, 'choose merge or separate'):
                c.export(a,b,root/'scan/decisions.json',root/'failed')
            self.assertFalse((root/'failed').exists())
            c.export(a,b,here/'examples/approved.json',root/'done')
            data = json.loads((root/'done/audit.json').read_text())
            rows = c.parse((root/'done/merged.ris').read_text())
            restored = [data['source_records'][key][i-1] for key,i in data['output_records'][0]['field_origins']]
            self.assertEqual(rows, [restored])
            self.assertEqual([v for k,v in rows[0] if k=='AU'], [v for k,v in c.parse(a.read_text())[0] if k=='AU'])
            self.assertIn(['KW','systematic reviews'], rows[0])
            self.assertTrue(any(tag=='T1' for tag,_ in rows[0]))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                c.export(a,b,here/'examples/approved.json',root/'done')
            altered = root/'changed.ris'
            altered.write_text(b.read_text()+'\n')
            with self.assertRaisesRegex(ValueError, 'fingerprints'):
                c.export(a,altered,here/'examples/approved.json',root/'stale')

    def test_duplicate_keys_every_level_and_edit_retry(self):
        examples = Path(__file__).parent/'examples'
        a, b = examples/'crossref.ris', examples/'variant.ris'
        approved = (examples/'approved.json').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            plan, out = Path(tmp)/'decisions.json', Path(tmp)/'new'
            for key in ('inputs', 'pairs', 'L', 'L1:R1', 'L1', 'TI'):
                with self.subTest(key=key):
                    token = f'"{key}":'
                    plan.write_text(approved.replace(token, token+'null, '+token, 1))
                    with self.assertRaisesRegex(ValueError, f'duplicate JSON key.*{key}'):
                        c.export(a,b,plan,out)
                    self.assertFalse(out.exists())
            plan.write_text(approved)
            c.export(a,b,plan,out)
            self.assertTrue((out/'audit.json').exists())

    def test_preview_surfaces_indirect_merge_and_author_order(self):
        def row(author):
            return [['TY','JOUR'], ['DO','10.1111/a'], ['AU',author]]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root/'a', root/'b'
            a.write_text(c.serialize([row('One'),row('Two')]))
            b.write_text(c.serialize([row('Three')]))
            _, hashes, pairs = c.snapshot(a,b)
            plan = root/'plan.json'
            c.dump(plan, {'schema':c.VERSION, 'inputs':hashes,'pairs':dict.fromkeys(pairs,'merge'),
                          'field_source':{'L1':{'AU':'R1'}}})
            report = c.preview(a,b,plan)
            group = report['merges'][0]
            self.assertEqual(group['members'], ['L1','L2','R1'])
            self.assertEqual(group['indirect_pair_count'], 1)
            self.assertEqual(len(group['direct_merges']), 2)
            authors = group['field_differences']['AU']
            self.assertEqual([v['value'] for v in authors if v['selected']], ['Three'])
            self.assertEqual(set(group['field_differences']), {'AU'})

if __name__ == '__main__':
    unittest.main()
