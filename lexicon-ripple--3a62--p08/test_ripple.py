import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from ripple import compare, main
from wordlist import AuditError, NS, Snapshot

ROOT = Path(__file__).resolve().parent


class RippleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="P08-3a62-tests-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        shutil.copytree(ROOT / "demo" / "before", self.base / "old")
        shutil.copytree(ROOT / "demo" / "after", self.base / "new")
        self.a = self.base / "old/wordlist.json"
        self.b = self.base / "new/wordlist.json"

    def compare(self):
        return compare(Snapshot(self.a), Snapshot(self.b))

    def test_example_replays(self):
        r = self.compare()
        self.assertEqual(r, json.loads((ROOT / "demo/audit.json").read_text()))
        self.assertEqual(r["summary"], dict(mapping_changes=7, affected_form_ids=11, changed_cells=10, review_items=8))
        f = {i['id']: i for i in r['forms']}
        self.assertEqual(f['F3']['causes'], ['language.mapping_changed', 'concept.mapping_changed'])
        self.assertEqual(f['F8']['causes'], ['concept.references_changed'])
        self.assertEqual(f['F8']['before']['cell'], f['F8']['after']['cell'])

    def test_equal_count_replacement(self):
        c = next(c for c in self.compare()['cells'] if c['concepticon_id'] == '9')
        self.assertEqual((c['before_count'], c['after_count'], c['removed'], c['added']), (1, 1, ['F12'], ['F11']))

    def test_transition_types(self):
        r = self.compare()
        self.assertEqual({x['id']:x['change'] for x in r['mappings']},
                         dict(C='remapped', D='entity_removed', N='entity_added', P='remapped',
                              T='ambiguity_changed', U='mapping_gained', V='mapping_lost'))
        pending = {i['id']: i for i in r['review'] if i['kind'] == 'form'}
        self.assertEqual(pending['F5']['after']['unresolved'], ['concept.ambiguous'])
        self.assertEqual(pending['F6']['before']['unresolved'], ['concept.unmapped'])
        self.assertIsNone(pending['F5']['after']['cell'])
        self.assertNotIn('F6', [i['id'] for i in r['forms']])

    def test_same_snapshot(self):
        s = Snapshot(self.a)
        r = compare(s,s)
        self.assertEqual([r['mappings'],r['forms'],r['cells']], [[],[],[]])
        self.assertGreater(len(r['review']), 0)

    def test_foreign_key_integrity_fails_atomically(self):
        p = self.b.parent / 'tokens.tsv'
        p.write_text(p.read_text().replace('F1\t01\t10','F1\t01\tunknown'))
        out = self.base / 'report.json'
        out.write_text('previous output')
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(main([str(self.a),str(self.b),'-o',str(out)]), 2)
        self.assertIn('dangling foreign key', err.getvalue())
        self.assertEqual(out.read_text(), 'previous output')

    def test_reordered_rows_and_columns(self):
        s = Snapshot(self.a)
        p = self.a.parent / 'records.tsv'
        lines = p.read_text().splitlines()
        p.write_text('\n'.join('\t'.join(reversed(line.split('\t'))) for line in [lines[0],*reversed(lines[1:])])+'\n')
        report = compare(s, Snapshot(self.a))
        self.assertFalse(report['forms'] or report['cells'] or report['mappings'])

    def test_duplicate_primary_key_and_foreign_target(self):
        p = self.a.parent / 'places.tsv'
        old = p.read_text()
        p.write_text(old + 'A\t09\tfake4321\n')
        with self.assertRaisesRegex(AuditError, 'duplicate'):
            Snapshot(self.a)
        p.write_text(old + 'D\t01\tfake4321\n')
        with self.assertRaisesRegex(AuditError, 'nonunique foreign-key target'):
            Snapshot(self.a)

    def test_multivalued_local_relation(self):
        p = self.a.parent / 'records.tsv'
        p.write_text(p.read_text().replace('F1\t01\t10', 'F1\t01\t10|20'))
        m = json.loads(self.a.read_text())
        column = m['tables'][2]['tableSchema']['columns'][2]
        column['separator'] = '|'
        self.a.write_text(json.dumps(m))
        f = next(i for i in self.compare()['forms'] if i['id']=='F1')
        self.assertEqual(f['before']['unresolved'], ['concept.multiple_references'])

    def test_wrong_ontology_and_resource(self):
        m = json.loads(self.a.read_text())
        m['tables'][2]['tableSchema']['foreignKeys'][0]['reference']['resource'] = 'prompts.tsv'
        self.a.write_text(json.dumps(m))
        with self.assertRaisesRegex(AuditError, 'wrong resource'):
            Snapshot(self.a)
        m['tables'][0]['dc:conformsTo'] = 'https://example.org/#LanguageTable'
        self.a.write_text(json.dumps(m))
        with self.assertRaisesRegex(AuditError, 'LanguageTable'):
            Snapshot(self.a)

    def test_absent_mapping_property_is_unmapped(self):
        m = json.loads(self.a.read_text())
        del m['tables'][0]['tableSchema']['columns'][2]['propertyUrl']
        self.a.write_text(json.dumps(m))
        self.assertEqual(Snapshot(self.a).maps['language']['A'], ())

    def test_input_output_collision(self):
        p = self.a.parent / 'records.tsv'
        original = p.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.a),str(self.b),'-o',str(p)]),2)
        self.assertEqual(p.read_bytes(),original)


if __name__ == '__main__':
    unittest.main()
