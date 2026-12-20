"""Operator-facing byte reconciliation on original simulated records."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
LAYOUT = ROOT / 'examples/layout.json'
# Independent, explicit field digits and untouched bookends, not codec output.
RECORD = bytes.fromhex('52 30 33 17 84 5B CA FE 00 12 5F 80')


class ComparisonTests(unittest.TestCase):
    def compare(self, left, right, code, layout=None):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            layout_path = LAYOUT
            if layout:
                layout_path = folder / 'layout.json'
                layout_path.write_text(json.dumps(layout))
            source = folder / 'source.bin'
            candidate = folder / 'candidate.bin'
            source.write_bytes(left)
            candidate.write_bytes(right)
            proc = subprocess.run([sys.executable, '-B', ROOT / 'compare.py', layout_path,
                                   source, candidate], text=True, capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertEqual(source.read_bytes(), left)
            self.assertEqual(candidate.read_bytes(), right)
            return proc.stdout, proc.stderr

    def test_amount_at_absolute_offset_and_sign(self):
        before = RECORD * 3
        after = bytearray(before)
        after[27:30] = bytes.fromhex('18 74 5B')
        text, _ = self.compare(before, after, 1)
        self.assertIn('record 3 | amount [27,30) | -178.45 -> -187.45 | sign B -> B', text)
        self.assertIn('byte 27: 17 -> 18', text)
        self.assertIn('byte 28: 84 -> 74', text)
        self.assertNotIn('byte 29:', text)
        self.assertIn('records=3 changed_records=1 changed_bytes=2 declared=2 undeclared=0', text)

    def test_same_value_new_sign_and_opaque_bytes_are_visible(self):
        after = bytearray(RECORD)
        after[0], after[5], after[7], after[11] = 0x42, 0x5D, 0xFF, 0x81
        text, _ = self.compare(RECORD, after, 1)
        self.assertIn('-178.45 -> -178.45 | sign B -> D', text)
        for offset in (0, 7, 11):
            self.assertIn(f'undeclared byte {offset}:', text)
        self.assertIn('changed_bytes=4 declared=1 undeclared=3', text)

    def test_clean_empty_and_unchanged(self):
        for data in (b'', RECORD):
            text, _ = self.compare(data, data, 0)
            self.assertIn('changed_records=0 changed_bytes=0 declared=0 undeclared=0', text)

    def test_invalid_or_unequal_late_records_emit_no_partial_statement(self):
        first_change = bytes.fromhex('52303318745BCAFE00125F80')
        corrupt = bytearray(RECORD)
        corrupt[4] = 0xF4
        for old, new, clue in [
            (RECORD * 2, first_change + corrupt, 'after: record 2, field amount, byte 16 high'),
            (RECORD + corrupt, first_change + RECORD, 'before: record 2, field amount, byte 16 high'),
            (RECORD + corrupt, RECORD + corrupt, 'before: record 2'),
            (RECORD * 2, first_change, 'record 2'),
            (RECORD, RECORD[:-1], 'record 1'),
            (RECORD[:-1], RECORD[:-1], 'record 1'),
        ]:
            with self.subTest(clue=clue):
                out, err = self.compare(old, new, 2)
                self.assertEqual(out, '')
                self.assertIn(clue, err)
                self.assertNotIn('Traceback', err)

    def test_adjacent_unsorted_fields_and_negative_zero(self):
        layout = {'record_length': 3, 'fields': [
            {'name': 'units', 'offset': 1, 'precision': 2, 'scale': 0, 'signs': 'unsigned'},
            {'name': 'cash', 'offset': 0, 'precision': 1, 'scale': 1, 'signs': 'host'}]}
        out, _ = self.compare(bytes.fromhex('0B000F'), bytes.fromhex('0C001F'), 1, layout)
        self.assertIn('cash [0,1) | -0.0 -> 0.0 | sign B -> C', out)
        self.assertIn('units [1,3) | 0 -> 1', out)
        self.assertIn('changed_bytes=2 declared=2 undeclared=0', out)


if __name__ == '__main__':
    unittest.main()
