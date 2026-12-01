import json
from pathlib import Path
import subprocess
import sys
import unittest

from examples.make_fixture import block, header, sample
from spool import inspect


def one(text, table=b'00', rate=b'25', **kwargs):
    return header(1, 1, table, rate) + block(7, 255, text, **kwargs)


def codes(doc):
    return [d['code'] for d in doc['diagnostics']]


class SpoolTests(unittest.TestCase):
    def test_cross_block_with_private_record(self):
        doc = inspect(sample())
        self.assertEqual(codes(doc), [])
        cue = doc['cues'][0]
        self.assertEqual(cue['accents'][0]['offsets'], [1151, 1296])
        self.assertEqual(cue['time_in']['frame'], 90337)
        self.assertTrue(cue['text'].endswith('Café du port.'))
        self.assertEqual(cue['block_offsets'], [1024, 1280])
        self.assertEqual(doc['blocks'][1]['role'], 'private')
        self.assertEqual(doc['cues'][1]['kind'], 'comment')

    def test_all_character_tables(self):
        for table, data, expected in [(b'00', b'\x24\xa4\xc8A', '¤$Ä'),
                                      (b'01', b'\xbc\xd8\xe0', 'Мир'),
                                      (b'02', b'\xc8', 'ب'), (b'03', b'\xd9', 'Ω'),
                                      (b'04', b'\xf9', 'ש')]:
            with self.subTest(table=table):
                doc = inspect(one(data, table))
                self.assertEqual(doc['cues'][0]['text'], expected)
                self.assertEqual(codes(doc), [])

    def test_unknowns_do_not_guess(self):
        data = bytearray(one(b'text', b'42', b'24'))
        data[:3] = b'999'
        doc = inspect(data)
        self.assertIsNone(doc['header']['title'])
        self.assertIsNone(doc['cues'][0]['text'])
        self.assertIsNone(doc['cues'][0]['time_in']['frame'])
        self.assertEqual(set(codes(doc)), {'unknown_table', 'unknown_rate', 'unknown_header_page'})

    def test_timecode_range_and_status(self):
        data = one(b'x', rate=b'30', start=(0, 1, 2, 29), end=(0, 1, 3, 0))
        self.assertEqual(inspect(data)['cues'][0]['time_in']['frame'], 1889)
        bad = bytearray(data)
        bad[6:8] = b'25'
        self.assertEqual(inspect(bad)['diagnostics'][0]['offset'], 1032)
        bad[255] = ord('0')
        self.assertIsNone(inspect(bad)['cues'][0]['time_in']['frame'])

    def test_reserved_and_other_group_do_not_merge(self):
        data = header(3, 2) + block(1, 0, b'A') + block(1, 240, b'private') + block(1, 255, b'B', group=2)
        doc = inspect(data)
        self.assertEqual([c['text'] for c in doc['cues']], ['A', 'B'])
        self.assertEqual(set(codes(doc)), {'reserved_extension', 'missing_final'})

    def test_malformed_ranges_and_missing_terminator(self):
        doc = inspect(one(b'A\x8fB') + b'abc')
        self.assertIn(('data_after_padding', 1042), [(d['code'], d['offset']) for d in doc['diagnostics']])
        self.assertEqual(doc['cues'][0]['text'], 'A')
        self.assertIn('missing_terminator', codes(inspect(one(b'x' * 112))))
        self.assertIn('short_block', codes(doc))

    def test_reserved_glyphs_and_unpaired_marks(self):
        doc = inspect(one(b'A\xc2\x8a\x87\xa6\xc3'))
        self.assertEqual(doc['cues'][0]['text'], 'A�\n���')
        self.assertEqual([d['offset'] for d in doc['diagnostics']], [1041, 1043, 1044, 1045])

    def test_detects_order_and_duplicate(self):
        doc = inspect(header(3, 1) + block(2, 3, b'1') + block(2, 255, b'2') + block(2, 255, b'3'))
        self.assertEqual(codes(doc), ['extension_order', 'duplicate_cue'])

    def test_cli_emits_parsable_recoverable_output(self):
        root = Path(__file__).resolve().parents[1]
        for data, status in [(sample(), 0), (b'bad', 2), (bytes(1024), 2)]:
            p = subprocess.run([sys.executable, '-B', root / 'spool.py', '--format', 'json', '-'],
                               input=data, capture_output=True)
            self.assertEqual(p.returncode, status)
            self.assertEqual(json.loads(p.stdout)['size'], len(data))
            self.assertEqual(p.stderr, b'')


if __name__ == '__main__':
    unittest.main()
