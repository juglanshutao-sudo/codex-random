"""Exercise public commands and inspect physical evidence; stdlib only."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from examples.make_example import build

APP = Path(__file__).resolve().with_name('fieldbook.py')


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dbf = self.root/'SITES.DBF'
        self.dbt = self.root/'sites.DBT'
        self.bundle = self.root/'result'
        self.dbf_raw, self.dbt_raw = build()
        self.dbf.write_bytes(self.dbf_raw)
        self.dbt.write_bytes(self.dbt_raw)

    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, APP, *map(str, args)], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout) if not code else result.stderr

    def export(self, *options, **kwargs):
        return self.run_cli('export', self.dbf, self.bundle, *options, **kwargs)

    def stream(self, name):
        return [json.loads(s) for s in (self.bundle/(name+'.jsonl')).read_text().splitlines()]

    def test_eight_sites_shared_pointer_and_integrity(self):
        summary = self.export('--encoding', 'cp850')
        self.assertEqual(summary['rows'], {'active': 6, 'deleted': 2})
        self.assertEqual(self.dbf.read_bytes(), (self.bundle/'source.dbf').read_bytes())
        self.assertEqual(self.dbt.read_bytes(), (self.bundle/'source.dbt').read_bytes())
        self.assertEqual(summary['issues'], {'invalid_pointer': 1, 'outside_file': 1, 'unterminated': 1})
        rows = self.stream('rows')
        self.assertEqual(rows[0]['fields'][4]['block'], rows[1]['fields'][4]['block'])
        memo = self.stream('memos')
        self.assertEqual([m['block'] for m in memo], [1, 3, 4, 5, 99])
        self.assertEqual(memo[0]['reference_count'], 2)
        self.assertEqual((memo[0]['end'], memo[0]['terminator_end']), (1023, 1025))
        self.assertIn('café', memo[1]['reading']['text'])
        self.assertNotIn('reading', memo[2])
        self.assertEqual(memo[2]['inspected_end'], memo[3]['start'])
        self.assertEqual(rows[5]['fields'][4]['status'], 'blank')
        self.assertEqual(self.run_cli('verify', self.bundle)['verified_sha256_members'], 5)

    def test_date_null_is_exact_and_malformed_dates_stay_visible(self):
        raw = bytearray(self.dbf_raw)
        head = int.from_bytes(raw[8:10], 'little')
        stride = int.from_bytes(raw[10:12], 'little')
        dates = [b'00000000', b'        ', b'19910614', b'19910229',
                 b'00000001', b'0000    ', b'1991XY14', b'19920229']
        offset = 1 + 12 + 6
        for i, token in enumerate(dates):
            start = head + i * stride + offset
            raw[start:start+8] = token
        self.dbf.write_bytes(raw)
        self.export('--encoding', 'cp850')
        values = [row['fields'][2] for row in self.stream('rows')]
        self.assertEqual([v['status'] for v in values],
                         ['blank', 'blank', 'valid', 'invalid_value', 'invalid_value',
                          'invalid_value', 'invalid_value', 'valid'])
        self.assertEqual([values[i]['value'] for i in (2, 7)], ['1991-06-14', '1992-02-29'])
        faults = [issue for issue in self.stream('issues') if issue['code'] == 'invalid_value']
        self.assertEqual([(f['row'], f['field'], f['at']) for f in faults],
                         [(i+1, 3, head+i*stride+offset) for i in (3, 4, 5, 6)])
        self.assertEqual((self.bundle/'source.dbf').read_bytes(), raw)

    def test_unmarked_encoding_and_bad_explicit_encoding(self):
        summary = self.export()
        self.assertEqual(summary['issues']['encoding_required'], 2)
        self.assertNotIn('text', self.stream('rows')[2]['fields'][0])
        dest = self.root/'utf'
        self.run_cli('export', self.dbf, dest, '--encoding', 'utf8')
        summary = json.loads((dest/'manifest.json').read_text())['summary']
        self.assertEqual(summary['issues']['decode_error'], 2)

    def test_missing_and_ambiguous_sidecar(self):
        alt = self.root/'SITES.dbt'
        alt.write_bytes(self.dbt_raw)
        self.export()
        self.assertEqual(self.stream('memos')[0]['status'], 'ambiguous_sidecar')
        self.assertEqual(sorted(self.stream('issues')[0]['candidates']), [alt.name, self.dbt.name])
        self.run_cli('export', self.dbf, self.root/'chosen', '--dbt', alt)
        self.assertTrue((self.root/'chosen/source.dbt').is_file())
        self.dbt.unlink()
        alt.unlink()
        self.run_cli('export', self.dbf, self.root/'alone')
        m = json.loads((self.root/'alone/manifest.json').read_text())
        self.assertEqual(m['sidecar_selection'], 'missing_sidecar')
        self.assertEqual(m['summary']['rows']['deleted'], 2)

    def test_memo_scan_cap_and_short_final_block(self):
        self.dbt.write_bytes(self.dbt_raw[:2600])
        s = self.export('--memo-limit', '100', '--encoding', 'cp850')
        self.assertIn('partial_dbt_block', s['issues'])
        memo = self.stream('memos')
        self.assertEqual(memo[0]['status'], 'scan_limit')
        self.assertEqual(memo[3]['reading']['text'], 'Confirmed separate site.')

    def test_third_party_writer_and_loss_of_last_terminator(self):
        fixture = APP.parent/'examples/third-party-db3'
        table = (fixture/'transects.dbf').read_bytes()
        memo = (fixture/'transects.dbt').read_bytes()
        self.dbf.write_bytes(table)
        self.dbt.write_bytes(memo)
        summary = self.export('--encoding', 'cp850')
        self.assertEqual(summary['rows'], {'active': 3, 'deleted': 1})
        self.assertEqual(summary['issues'], {})
        self.assertEqual(summary['memo_blocks'], {'terminated': 5})
        layout = json.loads((self.bundle/'manifest.json').read_text())['dbt_layout']
        self.assertEqual(layout['tail'], 'ends_at_memo_terminator')
        self.assertEqual(layout['trailing_bytes_after_whole_blocks'], len(memo) % 512)
        self.assertGreater(len(self.stream('memos')[0]['reading']['text']), 1024)
        self.assertEqual(self.stream('memos')[1]['reading']['text'], 'é'*511)
        self.assertNotIn(b'Obsolete measurement.', (self.bundle/'memos.jsonl').read_bytes())
        self.assertIn(b'Obsolete measurement.', (self.bundle/'source.dbt').read_bytes())
        self.dbt.write_bytes(memo[:-1])
        self.bundle = self.root/'short'
        short = self.export('--encoding', 'cp850')
        self.assertEqual(short['memo_blocks'], {'terminated': 4, 'unterminated': 1})
        self.assertEqual(short['issues'], {'unterminated': 1, 'partial_dbt_block': 1})
        layout = json.loads((self.bundle/'manifest.json').read_text())['dbt_layout']
        self.assertEqual(layout['tail'], 'unclassified_partial_block')
        self.assertNotIn('reading', self.stream('memos')[-1])

    def test_ambiguous_end_marker(self):
        raw = bytearray(self.dbt_raw)
        raw[530] = 0x1a
        self.dbt.write_bytes(raw)
        self.export()
        m = self.stream('memos')[0]
        self.assertEqual(m['status'], 'ambiguous_terminator')
        self.assertEqual(m['first_single_at'], 530)
        self.assertNotIn('reading', m)

    def test_header_pointer_unknown_flag_and_short_row(self):
        raw = bytearray(self.dbf_raw[:-8])
        head = int.from_bytes(raw[8:10], 'little')
        stride = int.from_bytes(raw[10:12], 'little')
        raw[head] = 0x3f
        raw[head+stride-10:head+stride] = b'         0'
        self.dbf.write_bytes(raw)
        s = self.export()
        self.assertEqual(s['rows']['unknown'], 1)
        self.assertEqual(len(self.stream('rows')), 7)
        for code in ('header_pointer', 'incomplete_row_set', 'unclassified_dbf_tail'):
            self.assertIn(code, s['issues'])

    def test_existing_export_and_integrity_failure(self):
        self.export()
        self.assertIn('exist', self.export(code=2).lower())
        (self.bundle/'source.dbf').write_bytes(b'new')
        self.assertIn('source.dbf', self.run_cli('verify', self.bundle, code=2))
        self.assertEqual(self.dbf.read_bytes(), self.dbf_raw)

    def test_reject_incompatible_families_and_descriptors(self):
        for idx, byte in [(0, 0x8b), (10, 0xff), (192, 0)]:
            with self.subTest(idx=idx):
                raw = bytearray(self.dbf_raw)
                raw[idx] = byte
                self.dbf.write_bytes(raw)
                self.export(code=2)
                self.assertFalse(self.bundle.exists())


if __name__ == '__main__':
    unittest.main()
