import tempfile
import unittest
import wave
from pathlib import Path

from listen import write_demo
from octave import run_case


class DemoTests(unittest.TestCase):
    def test_length_and_no_out_of_band_write(self):
        pairs, scales, _ = run_case(220, .0002, .0004, .65)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.wav"
            write_demo(path, pairs[3], scales, .65, seconds=1)
            with wave.open(str(path)) as audio:
                self.assertEqual(audio.getnframes(), 4*audio.getframerate())
                self.assertEqual((audio.getnchannels(), audio.getsampwidth()), (1, 2))
            path.unlink()
            pairs, scales, _ = run_case(2000, .1, .1, .65)
            with self.assertRaises(ValueError):
                write_demo(path, pairs[-1], scales, .65, seconds=1)
            self.assertFalse(path.exists())
