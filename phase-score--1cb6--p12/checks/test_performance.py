import sys
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare import write_pair
from render import write_wav
from score import compile_score, load, positions, validate


def pcm(path):
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2)


class PerformanceTest(unittest.TestCase):
    def setUp(self):
        self.s = load(ROOT/"examples/slipway.json")
        self.s["voices"] = self.s["voices"][:1]
        self.v = self.s["voices"][0]

    def test_circular_gaps_and_full_empty(self):
        self.assertEqual(positions(3,8), [0, 3, 6])
        for n in range(1, 129):
            self.assertEqual(positions(0,n), [])
            self.assertEqual(positions(n,n), list(range(n)))
            for k in range(1,n+1):
                seq = positions(k,n)
                gaps = [b-a for a,b in zip(seq, seq[1:]+[n])]
                self.assertEqual(len(set(seq)), k)
                self.assertLessEqual(max(gaps)-min(gaps), 1)

    def test_shared_cycle_mid_note_clipping(self):
        self.s["length"] = 241
        self.v.update(steps=15,hits=1,rotation=0,gate=100)
        self.s["voices"].append(dict(self.v,name="Other",steps=16))
        notes = compile_score(self.s)
        onsets = [{n.start//120 for n in notes if n.voice==i} for i in [0,1]]
        self.assertEqual(onsets[0] & onsets[1], {0,240})
        self.assertTrue(all((n.start,n.end)==(28800,28920) for n in notes[-2:]))

    def test_cues_do_not_retrigger_or_reset_motif(self):
        self.s["length"] = 12
        self.v.update(hits=1,steps=4,rotation=1,pitches=[50,52,53],gate=100)
        self.s["cues"] = [{"step":0,"name":"first","play":["Keel"]},
                          {"step":3,"name":"mute","play":[]},
                          {"step":7,"name":"unmute","play":["Keel"]},
                          {"step":10,"name":"carry","play":["Keel"]}]
        validate(self.s)
        self.assertEqual([(n.start,n.end,n.pitch) for n in compile_score(self.s)],
                         [(120,360,50),(1080,1440,53)])

    def test_muted_audio_onsets_and_pan(self):
        self.s.update(length=11, bpm=113)
        self.v.update(hits=2, steps=5, rotation=1, gate=50, pan=0, pitches=[60])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"solo.wav"
            write_wav(path,self.s,compile_score(self.s),32000)
            samples=pcm(path)
        def sample(step):
            return round(Fraction(step)*32000*530973/4_000_000)
        self.assertEqual(len(samples),sample(11))
        self.assertTrue(np.all(samples[:,1]==0))
        for step,gap in [(1,3),(4,2),(6,3),(9,2)]:
            start,off=sample(step),sample(Fraction(step)+Fraction(gap,2))
            self.assertGreater(np.max(np.abs(samples[start:start+150,0])),600)
            self.assertEqual(np.max(np.abs(samples[off:off+60,0])),0)
        self.assertFalse(samples[:sample(1)].any())

    def test_double_file_audition_absolute_slice(self):
        a=load(ROOT/"examples/tideline.json")
        b=load(ROOT/"examples/tideline-late.json")
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            write_pair(a,b,folder/"pair",32,16,None,32000)
            ab=pcm(folder/"pair"/"audition-ab.wav")
            start=round(Fraction(32*32000*535714,4_000_000))
            end=round(Fraction(48*32000*535714,4_000_000))
            span=end-start
            pause=round(Fraction(32000*535714,1_000_000))
            self.assertEqual(len(ab),2*span+pause)
            self.assertFalse(ab[span:span+pause].any())
            for f,s,offset in (("A",a,0),("B",b,span+pause)):
                write_wav(folder/f,s,compile_score(s),32000)
                np.testing.assert_array_equal(ab[offset:offset+span],pcm(folder/f)[start:end])
            self.assertFalse(np.array_equal(ab[:span],ab[-span:]))
