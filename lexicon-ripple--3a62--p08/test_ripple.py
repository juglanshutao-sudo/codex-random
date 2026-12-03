import contextlib
import csv
import io
import json
import hashlib
import os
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


    def test_each_declared_input_in_both_snapshots_is_protected(self):
        for metadata in (self.a, self.b):
            data = json.loads(metadata.read_text())
            data['tables'].append({'url':'notes%20sheet.tsv', 'tableSchema':{'columns':[{'name':'Note'}]}})
            data['dc:source'] = 'references.bib'
            metadata.write_text(json.dumps(data))
            for name in ('notes sheet.tsv', 'references.bib'):
                (metadata.parent / name).write_text('Note\ncurator original\n')
        targets = [source for directory in (self.a.parent,self.b.parent) for source in directory.iterdir()]
        symlink = self.base / 'note-link'
        symlink.symlink_to(self.b.parent / 'notes sheet.tsv')
        hardlink = self.base / 'bib-alias'
        os.link(self.a.parent / 'references.bib', hardlink)
        sources = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in targets}
        for target in [*targets, symlink, hardlink]:
            with self.subTest(target=target):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(main([str(self.a),str(self.b),'-o',str(target)]), 2)
                self.assertIn('output would overwrite input', err.getvalue())
        self.assertEqual(sources, {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in targets})
        self.assertTrue(symlink.is_symlink())
        self.assertTrue(hardlink.samefile(self.a.parent / 'references.bib'))

    def test_declared_missing_input_and_replaceable_report(self):
        data = json.loads(self.b.read_text())
        data['tables'].append({'url':'notes.tsv', 'tableSchema':'notes-schema.json'})
        self.b.write_text(json.dumps(data))
        for name in ('notes.tsv', 'notes-schema.json'):
            out = self.b.parent / name
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(self.a),str(self.b),'-o',str(out)]), 2)
            self.assertFalse(out.exists())
        report = self.b.parent / 'existing-report.json'
        report.write_text('old report')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.a),str(self.b),'-o',str(report)]), 0)
        self.assertEqual(json.loads(report.read_text())['summary'], self.compare()['summary'])

    def test_output_failure_leaves_no_staged_file(self):
        directory = self.base / 'cannot-be-a-report'
        directory.mkdir()
        original = set(self.base.iterdir())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.a),str(self.b),'-o',str(directory)]), 2)
        self.assertEqual(set(self.base.iterdir()), original)


    def test_local_change_with_identical_external_identity(self):
        shutil.copytree(self.a.parent, self.b.parent, dirs_exist_ok=True)
        p = self.b.parent / 'records.tsv'
        p.write_text(p.read_text().replace('F1\t01\t10', 'F1\t01\t20'))
        r = self.compare()
        self.assertEqual([r['mappings'],r['cells']], [[],[]])
        self.assertEqual([f['id'] for f in r['forms']], ['F1'])
        f = r['forms'][0]
        self.assertEqual(f['disposition'], 'same_external_cell')
        self.assertEqual(f['causes'], ['concept.references_changed'])
        for side, local_id, line in [('before','P',2),('after','Q',3)]:
            self.assertEqual(f[side]['cell'], ['demo1234', '1'])
            row = f[side]['parent_rows']['concept'][0]
            self.assertEqual((row['id'],row['ids'],row['resource'],row['line']),
                             (local_id,['1'],'prompts.tsv',line))
        merged = next(c for c in r['merged_cells'] if c['concepticon_id']=='1')
        self.assertEqual(sum(g['forms'] for g in merged['before']), sum(g['forms'] for g in merged['after']))
        self.assertNotEqual(merged['before'],merged['after'])

    def test_every_trace_resolves_to_reported_source_lines(self):
        report = self.compare()
        dispositions = {f['id']: f['disposition'] for f in report['forms']}
        self.assertEqual(len(dispositions), len(report['forms']))
        self.assertEqual({i:dispositions[i] for i in ('F0','F1','F3','F4','F5','F8','F10')},
                         dict(F0='form_removed',F1='moved_external_cell',F3='became_resolved',
                              F4='became_unresolved',F5='became_unresolved',
                              F8='same_external_cell',F10='form_added'))
        for form in report['forms']:
            for side, metadata in [('before',self.a),('after',self.b)]:
                src = form[side]
                if src is None:
                    continue
                def row_at(loc):
                    with (metadata.parent / loc['resource']).open(newline='') as source:
                        return list(csv.DictReader(source,delimiter='\t'))[loc['line']-2]
                token = row_at(src)
                self.assertEqual(token['token'], form['id'])
                for axis, local_col, external_col, source_col in [
                    ('language','site','gl','place'), ('concept','prompt','registry','link' if side=='before' else 'elicit')]:
                    for parent in src['parent_rows'][axis]:
                        row = row_at(parent)
                        self.assertEqual(row[local_col], parent['id'])
                        self.assertEqual(row['code'], token[source_col])
                        self.assertEqual(parent['join_key'], {'code':row['code']})
                        self.assertEqual(src['foreign_keys'][axis], {source_col:token[source_col]})
                        self.assertEqual(parent['mapping_column'], external_col)
                        values = [] if row[external_col] == 'NA' else row[external_col].split('|')
                        self.assertEqual(values,parent['ids'])

    def test_unresolved_to_unresolved_preserves_all_evidence(self):
        p = self.a.parent / 'prompts.tsv'
        p.write_text(p.read_text().replace('T\t50\t5', 'T\t50\tNA'))
        form = next(f for f in self.compare()['forms'] if f['id']=='F5')
        self.assertEqual(form['disposition'],'unresolved_both')
        self.assertEqual(form['before']['parent_rows']['concept'][0]['state'], 'unmapped')
        self.assertEqual(form['after']['parent_rows']['concept'][0]['ids'], ['5','6'])
        self.assertIsNone(form['after']['cell'])


if __name__ == '__main__':
    unittest.main()
