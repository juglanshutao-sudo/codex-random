import array
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parent


class Rehearsal(unittest.TestCase):
    def call(self, text, *args):
        return subprocess.run([sys.executable, str(ROOT / 'lantern_meter.py'), '-', *map(str, args)],
                              input=text, text=True, capture_output=True, cwd=ROOT)

    def test_shift_and_caesura(self):
        r = self.call('@meter SwS\n-moon +rise\n@meter w.S\n-we | +lift\n')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('01 S  [space]', r.stdout)
        self.assertIn('02 w  -moon', r.stdout)
        self.assertIn('03 S  +rise', r.stdout)
        self.assertIn('02 .  [breath]', r.stdout)
        self.assertIn('03 S  +lift', r.stdout)

    def test_subdivision_and_offbeat_stress(self):
        r = self.call('@meter Sw\n+close -as -rain\n')
        self.assertEqual(r.returncode, 0, r.stderr)
        # Exact split may be at either slot, but break ties in favor of a single first.
        self.assertIn('01 S  +close', r.stdout)
        self.assertIn('02 w  -as / -rain', r.stdout)
        r = self.call('@meter w\n+fall\n')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('stress differs', r.stdout)

    def test_wave_frames_pauses_peaks_and_line_change(self):
        text = '@bpm 137\n@meter Sw.\n+day -break |\n@bpm 91\n@meter S\n+雨 -落\n'
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'take.wav'
            r = self.call(text, '--wav', path)
            self.assertEqual(r.returncode, 0, r.stderr)
            with wave.open(str(path), 'rb') as wav:
                self.assertEqual((wav.getframerate(), wav.getnchannels(), wav.getsampwidth()), (16000, 1, 2))
                n = wav.getnframes()
                samples = array.array('h', wav.readframes(n))
            if sys.byteorder != 'little':
                samples.byteswap()
            # Absolute onset times hand-calculated from rational beat durations.
            self.assertEqual(n, 31571)
            edges = [0, 7007, 14015, 21022, 26297, 31571]
            peaks = [max(map(abs, samples[a:b])) for a, b in zip(edges, edges[1:])]
            self.assertEqual(peaks[2], 0)
            self.assertGreater(peaks[0], peaks[1] * 1.6)
            self.assertGreater(peaks[3], peaks[4] * 1.6)
            for i in (0, 1, 3, 4):
                self.assertGreater(abs(samples[edges[i]+1]), 0)
                self.assertEqual(samples[edges[i]+1000], 0)

    def test_bad_source_does_not_publish(self):
        for source in ('@meter .\n+word', '@bpm 0\n+sound', '@meter Sw\n+ok unmarked',
                       '@meter S\n+one -two -three'):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as d:
                track = Path(d) / 'exists.wav'
                track.write_bytes(b'old take')
                r = self.call(source, '--wav', track)
                self.assertEqual(r.returncode, 2)
                self.assertIn('line ', r.stderr)
                self.assertEqual(track.read_bytes(), b'old take')

    def test_conflicting_output(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / 'take'
            r = self.call('@meter S\n+read', '--score', dest, '--wav', dest)
            self.assertEqual(r.returncode, 2)
            self.assertFalse(dest.exists())


if __name__ == '__main__':
    unittest.main()
