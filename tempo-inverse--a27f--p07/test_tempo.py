from fractions import Fraction as Q
import unittest

try:
    from tempo import TempoMap, Event, MidiError
except ImportError:
    TempoMap = None


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(TempoMap, "tempo map has not been implemented")
        self.m = TempoMap(3, [Event(3, 750001, 0, 1, 30)], 12)

    def test_boundary_integral_and_inverse(self):
        for tick, us in [(0, 0), (1, Q(500000, 3)), (3, 500000),
                         (4, Q(2250001, 3)), (12, 2750003)]:
            with self.subTest(tick=tick):
                self.assertEqual(self.m.time_at(tick), us)
                self.assertEqual(self.m.tick_at(us), tick)
        for tick in range(13):
            self.assertEqual(self.m.tick_at(self.m.time_at(tick)), tick)

    def test_fractional_inverse_and_signed_residual(self):
        self.assertEqual(self.m.tick_at(250000), Q(3, 2))
        self.assertEqual(self.m.locate(250000, 'nearest')['residual_us'], '250000/3')
        self.assertEqual(self.m.locate(250000, 'floor')['residual_us'], '-250000/3')
        self.assertEqual(self.m.locate(250001, 'ceil')['tick'], 2)

    def test_conflict_preserves_provenance(self):
        events = [Event(0, 400000, 1, 3, 109), Event(0, 600000, 0, 2, 20)]
        with self.assertRaisesRegex(MidiError, 'conflict'):
            TempoMap(480, events, 480)
        first = TempoMap(480, events, 480, 'first')
        last = TempoMap(480, events, 480, 'last')
        self.assertEqual(first.time_at(480), 600000)
        self.assertEqual(last.time_at(480), 400000)
        self.assertEqual(len(last.segments[0].events), 2)

    def test_equal_simultaneous_events(self):
        self.assertEqual(TempoMap(2, [Event(0, 7, 0, 1, 20),
                                     Event(0, 7, 1, 1, 40)], 2).time_at(2), 7)


class FileTests(unittest.TestCase):
    @staticmethod
    def make(track, fmt=0, division=480):
        from examples.make_samples import chunk
        import struct
        return chunk(b'MThd', struct.pack('>HHH', fmt, 1, division)) + chunk(b'MTrk', bytes.fromhex(track))

    def parse(self, raw, policy='error'):
        import tempo
        self.assertTrue(hasattr(tempo, 'parse'), 'SMF parser is missing')
        return tempo.parse(raw, policy)

    def test_running_status_changes_event_boundaries(self):
        raw = self.make('00 90 3c 40 83 60 3d 00 00 c0 01 00 02 00 f0 02 7d f7 00 ff 51 03 03 d0 90 83 60 ff 2f 00')
        m = self.parse(raw)
        self.assertEqual(m.time_at(960), 750000)
        self.assertEqual(m.rows().__next__()['source'], None)
        self.assertEqual(m.segments[1].winner.event, 5)
        self.assertEqual(raw[m.segments[1].winner.offset], 255)

    def test_rejects_truncations(self):
        from examples.make_samples import build
        data = build()
        for end in range(len(data)):
            with self.subTest(end=end), self.assertRaises(MidiError):
                self.parse(data[:end])

    def test_invalid_track_events(self):
        for body in ['00 31 32', '00 90 ff 00', '81 80 80 80 00 ff 2f 00',
                     '00 ff 51 03 00 00 00 00 ff 2f 00', '00 f4', '00 90 30 01',
                     '00 ff 2f 00 00', '00 ff 51 01 21', '00 ff 2f 01 00',
                     '00 90 31 33 00 ff 01 00 00 32 34 00 ff 2f 00',
                     '00 90 31 33 00 f7 01 02 00 32 34 00 ff 2f 00']:
            with self.subTest(body=body), self.assertRaises(MidiError):
                self.parse(self.make(body))

    def test_unsupported_modes(self):
        for fmt, div in [(2, 480), (0, 0xe728), (0, 0)]:
            with self.subTest(fmt=fmt, div=div), self.assertRaises(MidiError):
                self.parse(self.make('00 ff 2f 00', fmt, div))

    def test_examples_round_trip(self):
        from examples.make_samples import build
        from pathlib import Path
        for conflict, name in [(False, 'cue.mid'), (True, 'disputed.mid')]:
            data = Path(__file__).with_name('examples').joinpath(name).read_bytes()
            self.assertEqual(data, build(conflict))
            m = self.parse(data, 'last')
            self.assertEqual(m.time_at(960), 1100000 if conflict else 1250000)
            for t in range(1441):
                self.assertEqual(m.tick_at(m.time_at(t)), t)

    def test_cli_success_and_failure(self):
        import json
        import subprocess
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parent
        def run(*args):
            return subprocess.run([sys.executable, 'tempo_cli.py', *args],
                                  cwd=root, capture_output=True, text=True)
        answer = run('examples/cue.mid', '--tick', '480', '--seconds', '0.4999', '--json')
        self.assertEqual(answer.returncode, 0, answer.stderr)
        result = json.loads(answer.stdout)
        self.assertEqual(result['forward'][0]['time_us'], '500000')
        self.assertEqual(result['inverse'][0]['residual_us'], '100')
        self.assertEqual(result['inverse'][0]['requested_segment_tick'], 0)
        self.assertEqual(result['inverse'][0]['rounded_segment_tick'], 480)
        failure = run('examples/disputed.mid', '--tick', '480')
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn('conflict at tick 480', failure.stderr)
        self.assertEqual(failure.stdout, '')
