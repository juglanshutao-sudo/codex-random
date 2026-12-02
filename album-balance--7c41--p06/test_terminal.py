"""Regression cases from the independent P07 review."""
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from verify import album, run, score


class TerminalPeak(unittest.TestCase):
    def test_last_impulse_is_in_peak_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            score(root / 'suite')
            for frames in (1, 88201):
                with self.subTest(frames=frames):
                    source = root / f'tail-{frames}.wav'
                    with wave.open(str(source), 'wb') as stream:
                        stream.setparams((2, 2, 44100, 0, 'NONE', ''))
                        stream.writeframes(bytes((frames - 1) * 4) + struct.pack('<hh', 32760, 32760))
                    dest = root / f'release-{frames}'
                    report = album([root/'suite'/'01-felt.wav', source], dest)
                    self.assertEqual(report['status'], 'peak_limited')
                    rendered = run('ffmpeg', '-v', 'error', '-i', dest/'002.wav',
                                   '-f', 'f64le', '-', binary=True).stdout
                    self.assertEqual(len(rendered), frames * 16)
                    left, right = struct.unpack('<dd', rendered[-16:])
                    expected = (32760/32768) * 10**(report['shared_gain_db']/20)
                    self.assertEqual(left, right)
                    self.assertAlmostEqual(left, expected, delta=2e-7)
                    self.assertLessEqual(20*math.log10(left), -1)
                    self.assertLessEqual(report['worst_output_dbtp'], -1)
