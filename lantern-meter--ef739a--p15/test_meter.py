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

    def test_optional_bom_on_utf8_source_and_stdin(self):
        plain = '@title 檐下\n@meter Sw\n+瓦 -背\n'
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            outputs = []
            for bom in ('', '\ufeff'):
                source = base / '檐下.lm'
                source.write_text(bom + plain, encoding='utf-8')
                for filepath in (str(source), '-'):
                    track = base / 'track.wav'
                    r = subprocess.run([sys.executable, 'lantern_meter.py', filepath, '--wav', str(track)],
                                       input=source.read_bytes(), capture_output=True, cwd=ROOT)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    outputs.append((r.stdout, track.read_bytes()))
            self.assertTrue(all(pair == outputs[0] for pair in outputs))
        self.assertEqual(self.call('\ufeff\ufeff'+plain).returncode, 2)
        self.assertEqual(self.call('@meter S\n\ufeff+雨').returncode, 2)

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

    def test_excerpt_with_count_in_after_tempo_change(self):
        from fractions import Fraction
        source = ('@bpm 60\n@meter S\n+omit\n@bpm 113\n@meter .S\n| +hear -it\n'
                  '@bpm 79\n@meter wS\n-we +come\n+leave -out\n')
        with tempfile.TemporaryDirectory() as d:
            track = Path(d) / 'excerpt.wav'
            r = self.call(source, '--lines', '2-3', '--count-in', '2', '--wav', track)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('2 beats', r.stdout)
            self.assertIn('113 BPM', r.stdout)
            self.assertIn('Line 2 · source 6', r.stdout)
            self.assertIn('Line 3 · source 9', r.stdout)
            self.assertNotIn('omit', r.stdout)
            self.assertNotIn('leave', r.stdout)
            with wave.open(str(track)) as w:
                samples = array.array('h', w.readframes(w.getnframes()))
            if sys.byteorder != 'little':
                samples.byteswap()
            at = Fraction()
            for sign, bpm, fraction in [('+',113,1), ('-',113,1), ('|',113,1),
                                         ('+',113,2), ('-',113,2), ('-',79,1), ('+',79,1)]:
                first = round(at * 16000)
                at += Fraction(60, bpm * fraction)
                end = round(at * 16000)
                seg = samples[first:end]
                self.assertEqual(max(map(abs, seg)), {'+':17019,'-':7767,'|':0}[sign])
                self.assertFalse(any(seg[640:]))
                if sign != '|':
                    self.assertEqual(seg[0], 0)
                    self.assertNotEqual(seg[1], 0)
            self.assertEqual(len(samples), round(at * 16000))
        solo = self.call(source, '--lines', '2', '--bpm', '120')
        self.assertEqual(solo.returncode, 0, solo.stderr)
        self.assertIn('0.000s  01 .  [breath]', solo.stdout)
        self.assertIn('0.500s  02 S  +hear / -it', solo.stdout)
        self.assertNotIn('Line 3', solo.stdout)

    def test_impossible_excerpt_preserves_existing_output(self):
        for flags in (('--lines','0'), ('--lines','2-1'), ('--lines','2'),
                      ('--lines','1-2'), ('--lines','1-'), ('--count-in','-1')):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as d:
                score = Path(d) / 'score'
                score.write_bytes(b'keep')
                r = self.call('@meter S\n+read', '--score', score, *flags)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(score.read_bytes(), b'keep')

    def test_conflicting_output(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / 'take'
            r = self.call('@meter S\n+read', '--score', dest, '--wav', dest)
            self.assertEqual(r.returncode, 2)
            self.assertFalse(dest.exists())


if __name__ == '__main__':
    unittest.main()
