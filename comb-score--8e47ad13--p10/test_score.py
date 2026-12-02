import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
import comb_score as c

SIMPLE = """title Étude
tempo 120
voice bell .2 .5 .8 -.5 .5
@ pickup
|
bell: . . . . A4! . . B4?
"""


def audio(path):
    with wave.open(str(path)) as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (c.RATE, 2, 2)
        return np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2)


class Studio(unittest.TestCase):
    def test_roundtrip(self):
        score = c.parse(SIMPLE)
        self.assertEqual(score.events, [(4, "bell", 69, 1.), (7, "bell", 71, .38)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"take"
            c.render(score, path)
            master = audio(path/"master.wav")
            self.assertFalse(master[:22050].any())
            self.assertTrue(master[22050:22150].any())
            np.testing.assert_array_equal(master, audio(path/"01.wav"))
            with self.assertRaises(ValueError):
                c.render(score, path)

    def test_timbre_and_tuning(self):
        def tone(pick=.2, damping=.5, decay=1.2):
            return c.pluck(69, c.Voice(pick, damping, decay, 0, 1), 1, 44)
        x = tone()
        hz = np.argmax(abs(np.fft.rfft(x[:8000] * np.hanning(8000), n=c.RATE*4))) / 4
        self.assertAlmostEqual(hz, 440, delta=1)
        rms = lambda s: np.sqrt(np.mean(s**2))
        self.assertLess(rms(x[-2205:]), .02*rms(x[100:2205]))
        self.assertGreater(rms(tone(decay=2)[11025:13230]), 5*rms(tone(decay=.6)[11025:13230]))
        def treble(sig):
            spect = abs(np.fft.rfft(sig[500:2500]*np.hanning(2000)))
            return sum(spect[500:]**2)/sum(spect**2)
        self.assertLess(treble(tone(damping=.9)), treble(tone(damping=.05)))
        self.assertGreater(rms(tone(pick=.09)-tone(pick=.4)), .01)

    def test_boundaries(self):
        for old, new in [('-.5','nan'), ('.2','0'), ('A4!','C#7'), ('A4!', 'A4+A4'),
                        ('B4?', ''), ('@ pickup','@ A\n@ pickup')]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                c.parse(SIMPLE.replace(old,new))
        self.assertEqual(c.pitch_number("Bb3"), c.pitch_number("A#3"))
        self.assertEqual(c.pitch_number("C2"),36)
        self.assertEqual(c.pitch_number("C7"),96)
