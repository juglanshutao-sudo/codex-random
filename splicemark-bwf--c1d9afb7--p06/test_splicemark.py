import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from make_demo import recording

ROOT = Path(__file__).resolve().parent
MID = 4665600000


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.a = self.base / 'boom.wav'
        self.b = self.base / 'room.wav'
        self.out = self.base / 'edit'
        self.a_values = [(1,), (2,), (3,), (45,), (5,), (6,)]
        self.b_values = [(7, -1), (45, -2), (9, -3)]

    def sources(self, bits=24, **kw):
        recording(self.a, 96000, 1, bits, MID, self.a_values)
        opts = dict(rate=96000, channels=2, bits=bits, start=MID + 2,
                    samples=self.b_values, extended=True)
        recording(self.b, **(opts | kw))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'splicemark.py'), *map(str, args)],
                              text=True, capture_output=True)

    def render(self, mode, *options):
        return self.cli('assemble', '--mode', mode, *options, '-o', self.out, self.a, self.b)

    def result(self, response):
        self.assertEqual(response.returncode, 0, response.stderr)
        with wave.open(str(self.out / 'audition.wav')) as f:
            self.assertEqual(f.getnchannels(), 3)
            width = f.getsampwidth()
            raw = f.readframes(f.getnframes())
        words = [int.from_bytes(raw[i:i+width], 'little', signed=True)
                 for i in range(0, len(raw), width)]
        return list(zip(words[::3], words[1::3], words[2::3])), json.loads((self.out / 'map.json').read_text())

    def test_union_orders_channels_preserves_high_word_and_fills(self):
        self.sources()
        rows, m = self.result(self.render('union'))
        self.assertEqual(rows, [(1,0,0),(2,0,0),(3,7,-1),(45,45,-2),(5,9,-3),(6,0,0)])
        self.assertEqual(m['start_reference'], MID)
        self.assertEqual(m['sources'][1]['pad_after'], 1)
        self.assertEqual(m['sources'][1]['channels_out'], [2,3])

    def test_intersection_reads_with_source_offsets(self):
        self.sources(bits=16)
        rows, m = self.result(self.render('intersection'))
        self.assertEqual(rows, [(3,7,-1),(45,45,-2),(5,9,-3)])
        self.assertEqual(m['sources'][0]['source_frames_used'], [2,5])

    def test_reject_invalid_metadata_or_missing_intersection(self):
        for kw, error in [({'rate':48000, 'start':12}, 'sample rate'), ({'date':'2026-02-30'}, 'date'),
                          ({'time':'27:01:02'}, 'time'), ({'start':96000*86400}, 'midnight'),
                          ({'start':MID+6}, 'overlap')]:
            with self.subTest(kw=kw):
                self.sources(**kw)
                res = self.render('intersection')
                self.assertNotEqual(res.returncode, 0)
                self.assertIn(error, res.stderr.lower())
                self.assertFalse(self.out.exists())

    def test_cross_midnight_and_preserve_existing_output(self):
        end = 86400 * 96000
        recording(self.a, 96000, 1, 32, end-2, self.a_values)
        recording(self.b, 96000, 2, 32, 0, self.b_values, date='2026-12-02')
        rows, m = self.result(self.render('intersection'))
        self.assertEqual(rows[0], (3,7,-1))
        self.assertEqual(m['start_date'], '2026-12-02')
        self.assertEqual(m['start_reference'], 0)
        res = self.render('union')
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(json.loads((self.out/'map.json').read_text()), m)

    def test_riff_corruption(self):
        self.sources()
        raw = self.b.read_bytes()
        for changed in [raw[:-2], raw.replace(b'bext', b'JUNK'), raw.replace(b'data',b'JUNK')]:
            self.b.write_bytes(changed)
            res = self.render('union')
            self.assertNotEqual(res.returncode, 0)
            self.assertNotIn('Traceback', res.stderr)
            self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
