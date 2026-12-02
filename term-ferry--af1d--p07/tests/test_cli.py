import csv
import gzip
import hashlib
import io
from contextlib import redirect_stdout
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import term_ferry

from ontology import InputError, Ontology, resolve


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'examples'


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.out = self.work / 'bundle'

    def run_batch(self, source, *args, obo=None):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'term_ferry.py'), 'migrate',
                               str(obo or FIXTURES / 'curation.obo'), str(source), '--out',
                               str(self.out), *args], capture_output=True, text=True)

    def rows(self, filename):
        with (self.out / filename).open(newline='') as handle:
            return list(csv.DictReader(handle, delimiter='\t'))

    def test_full_batch_audit_and_review_context(self):
        source = FIXTURES / 'bench.tsv'
        run = self.run_batch(source, '--fail-on-review')
        self.assertEqual(run.returncode, 3, run.stderr)
        summary = json.loads((self.out / 'manifest.json').read_text())
        self.assertEqual(summary['counts'], {'current': 1, 'migrated': 1, 'review': 6})
        self.assertEqual(summary['distinct_ids'], 7)
        self.assertEqual(summary['annotations']['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
        records = self.rows('annotations.tsv')
        self.assertEqual(records[0]['term_id'], 'GO:0005634')
        self.assertEqual(records[1]['term_id'], 'GO:9000003')
        review = self.rows('review.tsv')
        self.assertEqual([r['source_line'] for r in review[:2]], ['3', '4'])
        self.assertNotEqual(review[0]['context_json'], review[1]['context_json'])
        traces = [json.loads(line) for line in (self.out / 'traces.jsonl').read_text().splitlines()]
        self.assertEqual(len(traces), 7)
        self.assertTrue(any(t['cycles'] for t in traces))
        self.assertEqual(self.run_batch(source).returncode, 2)
        self.assertEqual(self.rows('annotations.tsv'), records)

    def test_gaf_preserves_other_fields_and_eol_and_checks_aspect(self):
        raw = (FIXTURES / 'bench.gaf').read_bytes().replace(b'\n', b'\r\n')
        raw += raw.splitlines(keepends=True)[3].replace(b'\tC\t', b'\tF\t').rstrip(b'\r\n')
        src = self.work / 'observations.gaf.gz'
        src.write_bytes(gzip.compress(raw))
        obo = self.work / 'snapshot.obo.gz'
        obo.write_bytes(gzip.compress((FIXTURES / 'curation.obo').read_bytes()))
        run = self.run_batch(src, obo=obo)
        self.assertEqual(run.returncode, 0, run.stderr)
        updated = (self.out / 'annotations.gaf').read_bytes()
        self.assertEqual(updated, raw.replace(b'GO:9000101', b'GO:0005634', 1))
        self.assertIn('gaf_aspect_mismatch', self.rows('review.tsv')[-1]['reasons'])

    def test_multiline_quoted_tsv_and_custom_header(self):
        source = self.work / 'notes.tsv'
        source.write_text('key\tid\n"first\nslide"\tGO:9000101\nB\t\n')
        run = self.run_batch(source, '--column', 'id')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(self.rows('annotations.tsv')[0], {'key': 'first\nslide', 'id': 'GO:0005634'})
        self.assertEqual(self.rows('review.tsv')[0]['source_line'], '4')

    def test_replacing_paths_during_migration_keeps_digests_of_parsed_bytes(self):
        for compressed in (False, True):
            with self.subTest(compressed=compressed):
                suffix = '.gz' if compressed else ''
                encode = gzip.compress if compressed else bytes
                annotation = self.work / ('rows.tsv' + suffix)
                obo = self.work / ('ontology.obo' + suffix)
                out = self.work / ('report-' + str(compressed))
                originals = {obo: encode((FIXTURES / 'curation.obo').read_bytes()),
                             annotation: encode(b'term_id\nGO:9000101\n')}
                for path, data in originals.items():
                    path.write_bytes(data)
                original_parse = term_ferry.migrate_tsv

                def substitute_then_read(source, dest, column, process):
                    for path in originals:
                        swap = self.work / 'replacement'
                        swap.write_bytes(encode(b'different content'))
                        swap.replace(path)
                    return original_parse(source, dest, column, process)

                with patch.object(term_ferry, 'migrate_tsv', substitute_then_read), redirect_stdout(io.StringIO()):
                    self.assertEqual(term_ferry.main(['migrate', str(obo), str(annotation),
                                                      '--out', str(out)]), 0)
                report = json.loads((out / 'manifest.json').read_text())
                self.assertEqual(report['ontology']['sha256'], hashlib.sha256(originals[obo]).hexdigest())
                self.assertEqual(report['annotations']['sha256'], hashlib.sha256(originals[annotation]).hexdigest())
                self.assertEqual((out / 'annotations.tsv').read_text(), 'term_id\nGO:0005634\n')

    def test_malformed_late_row_discards_partial_report(self):
        source = self.work / 'bad.tsv'
        source.write_text('term_id\tcontext\nGO:0005634\tknown\nshort\n')
        run = self.run_batch(source)
        self.assertEqual(run.returncode, 2)
        self.assertIn('line 3', run.stderr)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.work.iterdir()), [source])


class OboTests(unittest.TestCase):
    def test_comments_modifiers_and_irrelevant_stanza(self):
        obo = r"""format-version: 1.4
[Typedef]
id: X:t
[Term]
id: X:a
name: label \! with a continued \
word ! real comment
alt_id: X:old {source="training"} ! archived alias
"""
        ont = Ontology.read(io.StringIO(obo))
        self.assertEqual(ont.terms['X:a'].name, 'label ! with a continued word')
        self.assertEqual(resolve(ont, 'X:old')['target'], 'X:a')
        self.assertEqual(resolve(ont, 'X:t')['reasons'], ['unknown_id'])

    def test_alias_ownership_cannot_be_ambiguous(self):
        for extra in ['[Term]\nid: X:old', '[Term]\nid: X:b\nalt_id: X:old', '[Term]\nid: X:a']:
            with self.subTest(extra=extra), self.assertRaisesRegex(InputError, 'already claimed'):
                Ontology.read(io.StringIO('[Term]\nid: X:a\nalt_id: X:old\n' + extra))

    def test_deep_chain_avoids_call_stack_limit(self):
        obo = ''.join(f'[Term]\nid: T:{i}\nis_obsolete: true\nreplaced_by: T:{i + 1}\n' for i in range(1500))
        result = resolve(Ontology.read(io.StringIO(obo + '[Term]\nid: T:1500\n')), 'T:0')
        self.assertEqual(result['target'], 'T:1500')
        self.assertEqual(len(result['edges']), 1500)
