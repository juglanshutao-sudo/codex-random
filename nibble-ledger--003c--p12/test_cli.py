import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAYOUT = ROOT / 'examples/layout.json'
BINARY = ROOT / 'examples/ledger.bin'


class RecordWorkflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.csv = self.base / 'rows.csv'
        self.bin = self.base / 'out.bin'

    def run_cli(self, mode, source, output, layout=LAYOUT, expected=0):
        p = subprocess.run([sys.executable, '-B', str(ROOT / 'ledger.py'), mode,
                            str(layout), str(source), str(output)], capture_output=True, text=True)
        self.assertEqual(p.returncode, expected, p.stderr)
        self.assertNotIn('Traceback', p.stderr)
        return p.stderr

    def read_rows(self):
        with self.csv.open(newline='') as stream:
            return list(csv.DictReader(stream))

    def test_raw_dump_edit_and_reopen(self):
        self.run_cli('decode', BINARY, self.csv)
        rows = self.read_rows()
        self.assertEqual([(r['amount'], r['units']) for r in rows],
                         [('123.45', '123'), ('-0.00', '0'), ('-0.01', '9999')])
        self.assertEqual(rows[1]['record_hex'], 'C2F0F200000BBEEF00000FFF')
        self.run_cli('encode', self.csv, self.bin)
        self.assertEqual(self.bin.read_bytes(), BINARY.read_bytes())
        rows[0]['amount'] = '-17.09'
        rows[1]['amount'] = '-7.25'
        with self.csv.open('w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        self.run_cli('encode', self.csv, self.bin)
        self.assertEqual(self.bin.read_bytes()[:24], bytes.fromhex(
            'C1F0F101709DDEAD00123F40 C2F0F200725BBEEF00000FFF'))
        self.run_cli('decode', self.bin, self.csv)
        self.assertEqual([r['amount'] for r in self.read_rows()], ['-17.09', '-7.25', '-0.01'])

    def test_bom_and_reference_completeness(self):
        from verify_aws import AWS_FIELDS, check_header
        check_header(['record', 'record_hex', *AWS_FIELDS])
        for names in (AWS_FIELDS[:-1], list(reversed(AWS_FIELDS))):
            with self.assertRaises(ValueError):
                check_header(['record', 'record_hex', *names])
        self.csv.write_text('units,amount\n42,-0.00\n', encoding='utf-8-sig')
        self.run_cli('encode', self.csv, self.bin)
        self.assertEqual(len(self.bin.read_bytes()), 12)

    def test_streamed_damage_report(self):
        raw = bytearray(BINARY.read_bytes())
        raw[15] = 0x0A
        raw[22] = 0x01
        self.bin.write_bytes(raw + b'xx')
        self.run_cli('audit', self.bin, self.csv, expected=1)
        hits = [json.loads(line) for line in self.csv.read_text().splitlines()]
        self.assertEqual([(r['field'], r['record'], r['byte']) for r in hits[:2]],
                         [('amount', 2, 15), ('units', 2, 22)])
        self.assertEqual(hits[2]['first_missing_offset'], 38)
        self.assertEqual(hits[-1], {'kind': 'summary', 'complete_records': 3, 'bad_records': 1,
                                   'bad_fields': 2, 'trailing_bytes': 2})
        self.run_cli('audit', BINARY, self.csv)
        self.assertEqual(len(self.csv.read_text().splitlines()), 1)

    def test_new_rows_zero_fill_gaps(self):
        self.csv.write_text('units,amount\n42,-0.00\n')
        self.run_cli('encode', self.csv, self.bin)
        self.assertEqual(self.bin.read_bytes(), bytes.fromhex('00000000000D000000042F00'))

    def test_late_failure_keeps_destination_and_identifies_byte(self):
        raw = bytearray(BINARY.read_bytes())
        raw[15] = 0x0A
        self.bin.write_bytes(raw)
        self.csv.write_text('original')
        msg = self.run_cli('decode', self.bin, self.csv, expected=2)
        for clue in ('record 2', 'amount', 'byte 15', 'low', 'digit A'):
            self.assertIn(clue, msg)
        self.assertEqual(self.csv.read_text(), 'original')
        self.bin.write_bytes(BINARY.read_bytes()[:-1])
        msg = self.run_cli('decode', self.bin, self.csv, expected=2)
        self.assertIn('record 3', msg)
        self.assertIn('byte 35', msg)
        self.assertEqual(self.csv.read_text(), 'original')
        self.assertEqual(set(self.base.iterdir()), {self.bin, self.csv})

    def test_csv_failures_leave_binary_intact(self):
        self.bin.write_bytes(b'keep')
        cases = [('amount,units\n1.00,1\n0.001,0\n', 'record 2'),
                 ('amount,units\n1\n', 'column'),
                 ('amount,units\n1,2,3\n', 'column'),
                 ('amount,amount\n1,2\n', 'header'),
                 ('amount,units,typo\n1,2,3\n', 'header'),
                 ('record,amount,units\n8,1,1\n', 'record'),
                 ('record_hex,amount,units\nFF,1,1\n', 'record_hex'),
                 ('record_hex,amount,units\nC1F0F1123470DEAD00123F40,1,1\n', 'sign')]
        for content, clue in cases:
            with self.subTest(content=content):
                self.csv.write_text(content)
                msg = self.run_cli('encode', self.csv, self.bin, expected=2)
                self.assertIn(clue, msg)
                self.assertEqual(self.bin.read_bytes(), b'keep')

    def test_invalid_layouts_and_output_alias(self):
        for key, value in [('offset', 4), ('offset', 12), ('precision', 32),
                           ('precision', False), ('signs', 'signed'), ('scale', 5),
                           ('name', 'amount'), ('name', 'record_hex'), ('oops', 1)]:
            data = json.loads(LAYOUT.read_text())
            data['fields'][1][key] = value
            self.csv.write_text(json.dumps(data))
            with self.subTest(key=key, value=value):
                self.run_cli('decode', BINARY, self.bin, layout=self.csv, expected=2)
                self.assertFalse(self.bin.exists())
        self.bin.write_bytes(BINARY.read_bytes())
        self.run_cli('decode', self.bin, self.bin, expected=2)
        self.assertEqual(self.bin.read_bytes(), BINARY.read_bytes())

    def test_empty_batch(self):
        self.bin.write_bytes(b'')
        self.run_cli('decode', self.bin, self.csv)
        self.assertEqual(self.read_rows(), [])
        self.run_cli('encode', self.csv, self.bin)
        self.assertEqual(self.bin.read_bytes(), b'')
