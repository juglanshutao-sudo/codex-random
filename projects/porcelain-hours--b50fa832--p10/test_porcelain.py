import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from porcelain import ceramic, save_wav, true_peak
from score import BOWLS, MOTIF, compose, read_score, write_score


class PerformanceTests(unittest.TestCase):
    def test_edition_and_return(self):
        score = compose(811)
        self.assertEqual(score, read_score(Path(__file__).parent/"edition/811.csv"))
        self.assertEqual([e.midi for e in score if e.phrase=="unanswered"], list(MOTIF[:4]))
        final = [e for e in score if e.phrase=="completed"]
        self.assertEqual([e.midi+7 for e in final], list(MOTIF))
        self.assertEqual({e.bowl for e in score if e.sec>=206}, {"Cobalt"})
        self.assertEqual({e.bowl for e in score if 110<=e.sec<150}, set(BOWLS))
        self.assertEqual(final[-1].touch, "held")

    def test_seed_changes_the_middle_preserves_bookends(self):
        master = compose(811)
        for seed in (-13, 0, 73, 2601, 2**61):
            other = compose(seed)
            self.assertEqual(other,compose(seed))
            self.assertEqual([e for e in master if e.sec<12 or e.sec>=206],
                             [e for e in other if e.sec<12 or e.sec>=206])
            self.assertNotEqual([e.sec for e in master if e.phrase=="turn ornament"],
                                [e.sec for e in other if e.phrase=="turn ornament"])
            self.assertTrue(all(0 < e.strength <= 1.2 for e in other))

    def test_score_round_trip_and_damaged_records(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"s.csv"
            write_score(path, compose(-11))
            self.assertEqual(compose(-11), read_score(path))
            header = path.read_text().splitlines()[0]
            for invalid in ("nan,Moon,62,.5,felt,tag", "1,Moon,105,.5,felt,tag",
                            "2,Glass,65,.6,edge,tag", "1,Moon,55,0,felt,tag",
                            "1,Moon,55,.7,no_touch,tag",
                            "3,Moon,60,.5,rim,tag\n2,Moon,62,.4,felt,tag"):
                path.write_text(header+"\n"+invalid)
                with self.assertRaises(ValueError):
                    read_score(path)

    def test_materials_are_distinct_at_one_pitch(self):
        signatures = []
        for name in BOWLS:
            x = ceramic(name, 69, "felt", 24000)
            amplitudes = np.abs(np.fft.rfft(x[:12000]*np.hanning(12000)))
            signatures.append(amplitudes/np.linalg.norm(amplitudes))
        for i, sig in enumerate(signatures):
            self.assertLess(max([0]+[np.dot(sig, other) for other in signatures[:i]]), .999)

    def test_pcm24_byte_order_and_oversampled_peak(self):
        mix = np.array([[0,-1],[.5,1]], dtype=np.float64)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"short.wav"
            save_wav(path, mix, 48000)
            with wave.open(str(path)) as file:
                self.assertEqual(file.getparams()[:4], (2,3,48000,2))
                self.assertEqual(file.readframes(2).hex(),"000000010080000040ffff7f")
        t = np.arange(131200)
        samples = np.cos(2*np.pi*t*.25 + np.pi/4)
        self.assertGreater(true_peak(np.stack([samples,samples],axis=1)), .98)


if __name__=="__main__":
    unittest.main()
