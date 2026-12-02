import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
POINT = struct.pack('<idd', 1, 1.25, 3.5)
NULL = struct.pack('<i', 0)


def source(records=(POINT, NULL, POINT), kind=1):
    raw = bytearray(100)
    struct.pack_into('>i', raw, 0, 9994)
    struct.pack_into('<ii', raw, 28, 1000, kind)
    for i, body in enumerate(records, 1):
        raw += struct.pack('>ii', i, len(body) // 2) + body
    struct.pack_into('>i', raw, 24, len(raw) // 2)
    return raw


class Recovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.shp = Path(self.temp.name) / 'private-place.shp'
        self.shx = self.shp.with_suffix('.shx')
        self.shp.write_bytes(source())

    def cli(self, cmd, *args, code):
        proc = subprocess.run([sys.executable, '-B', str(ROOT / 'shape_offset.py'), cmd,
                               str(self.shp), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn('private-place', proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def test_absent_rebuild_matches_words(self):
        self.assertEqual(self.cli('audit', code=1)['inspected_index']['status'], 'missing')
        self.cli('rebuild', '--out', self.shx, code=0)
        self.assertEqual(struct.unpack('>6i', self.shx.read_bytes()[100:]), (50, 10, 64, 2, 70, 10))
        self.assertEqual(self.cli('audit', code=0)['inspected_index']['status'], 'matching')

    def test_empty_and_point_z_with_optional_measure(self):
        for shapes, kind in [([], 3), ([struct.pack('<iddd', 11, 1, 2, 3),
                                       struct.pack('<idddd', 11, 1, 2, 3, 4)], 11)]:
            self.shp.write_bytes(source(shapes, kind))
            self.assertEqual(self.cli('rebuild', '--out', self.shx, code=0)['records'], len(shapes))
            self.shx.unlink()

    def test_truncated_sources_leave_no_candidates(self):
        original = source()
        def changed(at, fmt, value, base=original):
            result = bytearray(base)
            struct.pack_into(fmt, result, at, value)
            return result
        cut = original[:-8]
        tail = original + b'xx'
        cases = [('short_header', b'bad'), ('file_code', changed(0, '>i', 0)),
                 ('version', changed(28, '<i', 1)), ('header_shape_type', changed(32, '<i', 99)),
                 ('declared_file_size', cut), ('record_sequence', changed(128, '>i', 1)),
                 ('record_length', changed(104, '>i', -1)), ('record_length', changed(24, '>i', len(cut)//2, cut)),
                 ('record_header_incomplete', changed(24, '>i', len(tail)//2, tail)),
                 ('record_shape_type', changed(108, '<i', 5)),
                 ('point_or_null_layout', source([NULL+b'xx'])),
                 ('geometry_prefix', source([struct.pack('<i', 3)],3)),
                 ('geometry_counts', source([struct.pack('<i4dii',3,0,0,1,1,3,1)],3)),
                 ('coordinate_array_layout', source([struct.pack('<i4di',8,0,0,1,1,2)],8)),
                 ('part_start', source([struct.pack('<i4diii4d',3,0,0,1,1,1,2,1,0,0,1,1)],3))]
        self.shx.write_bytes(b'existing index')
        out = self.shx.with_name('candidate.shx')
        for want, raw in cases:
            with self.subTest(want=want):
                self.shp.write_bytes(raw)
                result = self.cli('rebuild', '--out', out, code=2)
                self.assertEqual(result['error'], want)
                self.assertFalse(out.exists())
                self.assertFalse(list(self.shp.parent.glob('.shx-*')))
                self.assertEqual(self.shx.read_bytes(), b'existing index')
                self.assertEqual(self.shp.read_bytes(), raw)

    def test_refuses_duplicate_publication(self):
        self.shx.write_bytes(b'sentinel')
        result = self.cli('rebuild', '--out', self.shx, code=2)
        self.assertEqual(result['error'], 'output_exists')
        self.assertEqual(self.shx.read_bytes(), b'sentinel')

    def test_explain_follows_actual_pointer_into_validated_record_regions(self):
        self.cli('rebuild', '--out', self.shx, code=0)
        correct = self.shx.read_bytes()
        for words, expected in [
            (-1, {'region': 'before_file'}), (2, {'region': 'file_header', 'byte_in_region': 4}),
            (64, {'region': 'record_header', 'record': 2, 'byte_in_region': 0}),
            (72, {'region': 'record_header', 'record': 3, 'byte_in_region': 4}),
            (75, {'region': 'record_contents', 'record': 3, 'byte_in_region': 2}),
            (84, {'region': 'end_of_file'}), (90000, {'region': 'past_eof'})]:
            with self.subTest(words=words):
                bad = bytearray(correct)
                struct.pack_into('>i', bad, 100, words)
                self.shx.write_bytes(bad)
                diff = self.cli('audit', '--explain', code=1)['inspected_index']['first_differences']
                self.assertEqual(diff[0]['lands_in'], expected)
                self.assertEqual(self.shx.read_bytes(), bad)

    def test_missing_tail_is_complete_even_after_first_details_are_capped(self):
        self.shp.write_bytes(source([POINT] * 40))
        self.cli('rebuild', '--out', self.shx, code=0)
        correct = self.shx.read_bytes()
        for length, partial_number, first_missing in [(99, None, 1), (100, None, 1),
                (104, 1, 2), (108, None, 2), (108 + 8 * 22 + 3, 24, 25)]:
            bad = bytearray(correct[:length])
            for pos in range(100, length - 7, 8):
                struct.pack_into('>ii', bad, pos, -1, 0)
            self.shx.write_bytes(bad)
            result = self.cli('audit', code=1)['inspected_index']
            self.assertEqual(result['missing_records'], dict(first=first_missing, last=40,
                             count=41-first_missing, shx_byte=100+8*(first_missing-1)))
            if partial_number:
                self.assertEqual(result['partial_record'], dict(record=partial_number,
                                 shx_byte=100+8*(partial_number-1), bytes_read=(length-100)%8))
            else:
                self.assertIsNone(result['partial_record'])
            if length > 275:
                self.assertEqual(len(result['first_differences']), 20)
                self.assertGreater(result['difference_count'], 20)

    def test_compare_short_and_trailing(self):
        self.cli('rebuild', '--out', self.shx, code=0)
        correct = self.shx.read_bytes()
        for raw in (correct[:49], correct[:106], correct[:108], correct+b'X'):
            self.shx.write_bytes(raw)
            result = self.cli('audit', code=1)['inspected_index']
            self.assertIn('index_physical_size', [d['code'] for d in result['first_differences']])

    def test_uppercase_companion_and_ambiguous_pair(self):
        upper = self.shx.with_suffix('.SHX')
        self.cli('rebuild', '--out', upper, code=0)
        self.cli('audit', code=0)
        self.shx.write_bytes(b'junk')
        self.assertEqual(self.cli('audit', code=2)['error'], 'ambiguous_index_use_explicit_path')
        self.cli('audit', '--index', upper, code=0)


if __name__ == '__main__':
    unittest.main()
