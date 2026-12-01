import io
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from examples.make_fixture import fixture
from islands import FormatError, read_timeline, seconds

ROOT = Path(__file__).resolve().parents[1]


class TimelineTests(unittest.TestCase):
    def load(self, **options):
        return read_timeline(io.BytesIO(fixture(**options)))

    def test_islands_and_unicode_annotation(self):
        timeline = self.load()
        self.assertEqual(list(timeline.spans()), [
            ('recorded', F(1, 8), F(17, 8), 0, 1),
            ('gap', F(17, 8), F(41, 8), None, None),
            ('recorded', F(41, 8), F(49, 8), 2, 2)])
        self.assertEqual(timeline.events, [(2, 3, F(45, 8), F(1, 4), 'Marker α')])

    def test_roundtrip_every_sample_at_both_rates(self):
        t = self.load()
        for signal in (0, 2):
            for i in range(len(t.starts) * t.signals[signal].samples):
                point = t.sample(signal, i)
                self.assertEqual(t.locate(signal, F(point['elapsed_s'])), point)
        self.assertEqual(t.sample(2, 7)['elapsed_s'], '131/24')
        self.assertEqual(t.sample(0, 8)['local_clock'], '2000-01-02T00:00:03.125')

    def test_half_open_bounds(self):
        t = self.load()
        self.assertEqual(t.locate(0, F(17, 8))['status'], 'gap')
        self.assertEqual(t.locate(0, F(41, 8))['sample'], 8)
        self.assertEqual(t.locate(0, F(49, 8))['status'], 'after')
        self.assertEqual(t.locate(0, F(0))['status'], 'before')
        chosen = t.locate(0, F(11, 2))
        self.assertEqual(chosen['elapsed_s'], '5.375')
        self.assertEqual(chosen['offset_s'], '0.125')

    def test_declared_counts_and_format(self):
        self.assertEqual(len(self.load(declared=-1).starts), 3)
        for options in ({'declared': 4}, {'declared': -2}, {'mode': ''},
                        {'duration': '0'}, {'mode': 'EDF+C'},
                        {'onsets': ('+1',)}, {'onsets': ('+0', '+0.5')},
                        {'onsets': ('+0', '1')}, {'onsets': ('+0', '+1e0')}):
            with self.subTest(options=options), self.assertRaises(FormatError):
                self.load(**options)
        t = self.load(onsets=('+0', '+1'), mode='EDF+C')
        self.assertEqual(len(list(t.spans())), 1)
        self.assertEqual(len(list(self.load(declared=-1, onsets=()).spans())), 0)

    def test_truncation(self):
        raw = fixture(declared=-1)
        for length in (100, 1250, len(raw) - 1):
            with self.subTest(length=length), self.assertRaises(FormatError):
                read_timeline(io.BytesIO(raw[:length]))

    def test_single_clock_tal_with_named_event(self):
        data = fixture(onsets=('+0',))
        raw = data[:1288] + b'+0\x14\x14pulse\x14\0'.ljust(64, b'\0') + data[1352:]
        self.assertEqual(read_timeline(io.BytesIO(raw)).events[0][-1], 'pulse')

    def test_invalid_annotations(self):
        data = fixture(onsets=('+0',))
        for bad in (b'+0\x14event\x14\0', b'\0+0\x14\x14\0', b'+0\x14\x14\0\0+1\x14a\x14\0',
                    b'+0\x14\x14\0+1\x14\xff\x14\0', b'+0\x14\x14\0+1\x14bad\x01\x14\0'):
            with self.subTest(bad=bad), self.assertRaises(FormatError):
                read_timeline(io.BytesIO(data[:1288] + bad.ljust(64, b'\0') + data[1352:]))

    def test_no_waveform_access(self):
        class Guarded(io.BytesIO):
            def read(self, n=-1):
                offset = self.tell()
                if offset >= 1280:
                    self_offset = (offset - 1280) % 126
                    assert (self_offset, n) in ((8, 64), (78, 48))
                return super().read(n)
        t = read_timeline(Guarded(fixture()))
        self.assertEqual(t.sample(0, 8)['elapsed_s'], '5.125')

    def test_domain_errors(self):
        t = self.load()
        for sig, sample in ((1, 0), (-1, 0), (4, 0), (0, -1), (0, 12)):
            with self.assertRaises(ValueError):
                t.sample(sig, sample)
        self.assertEqual(seconds(F(-1, 40)), '-0.025')

    def test_error_cli_emits_no_partial_csv(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / 'bad.edf'
            bad.write_bytes(fixture()[:-1])
            run = subprocess.run([sys.executable, ROOT / 'islands.py', 'spans', bad],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, '')
            self.assertIn('record', run.stderr)


if __name__ == '__main__':
    unittest.main()
