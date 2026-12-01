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

if __name__ == '__main__':
    unittest.main()
