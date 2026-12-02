import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import spectral_still as still
from evidence.measure import experiment, score, write_wav


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.source = self.dir/"input.wav"
        self.score = self.dir/"score.json"
        self.out = self.dir/"out.wav"
        self.ledger = self.dir/"out.ledger.json"
        write_wav(self.source, np.sin(np.arange(4000)*.433)*.2)
        self.score.write_text(json.dumps(score(.05,(.15,),(.2,.2))))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"spectral_still.py"), *map(str,args)],
                              capture_output=True, text=True)

    def test_build_edit_replay_and_audit(self):
        original = self.score.read_bytes()
        revision = self.dir/"variation.json"
        for args in [
            ["new", self.source, self.dir/"starter.json"],
            ["inspect", self.source], ["edit",self.source,self.score,"g2",revision,"--duration",".4","--to",".025"],
            ["render",self.source,self.score,self.out], ["render",self.source,revision,self.dir/"revised.wav"],
            ["render",self.source,self.score,self.dir/"replay.wav"],
        ]:
            proc = self.cli(*args)
            self.assertEqual(proc.returncode,0,proc.stderr)
        record = json.loads(self.ledger.read_bytes())
        digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertEqual(record["source_sha256"], digest(self.source))
        self.assertEqual(record["output_sha256"], digest(self.out))
        self.assertEqual(record["score_sha256"], digest(self.score))
        self.assertEqual(self.out.read_bytes(), (self.dir/"replay.wav").read_bytes())
        self.assertEqual(self.score.read_bytes(), original)
        self.assertEqual(record["output_frames"],5600)
        self.assertEqual(json.loads((self.dir/"revised.ledger.json").read_bytes())["output_frames"],8800)

    def test_existing_output_or_input_cannot_be_replaced(self):
        self.ledger.write_text("prior ledger")
        p = self.cli("render",self.source,self.score,self.out)
        self.assertEqual(p.returncode,2)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.ledger.read_text(),"prior ledger")
        before = self.source.read_bytes()
        self.assertEqual(self.cli("render",self.source,self.score,self.source).returncode,2)
        self.assertEqual(self.source.read_bytes(),before)

    def test_one_sample_silence_and_cumulative_rounding(self):
        write_wav(self.source, np.zeros(1))
        self.score.write_text(json.dumps(score(0,(".00009",),(".00009",),(".00009",))))
        rec = still.render(self.source,self.score,self.out,self.ledger)
        self.assertEqual(rec["output_frames"],4)
        self.assertEqual([g["out_end"] for g in rec["gestures"]],[1,3,4])
        with wave.open(str(self.out),"rb") as out:
            self.assertEqual(out.readframes(4),b"\x00"*8)

    def test_decimal_half_sample_from_public_render(self):
        with wave.open(str(self.source), "wb") as wav:
            wav.setparams((1, 2, 8000, 1, "NONE", ""))
            wav.writeframes(bytes(2))
        below = "0.00018749999999999999999999999999999999999"
        cases = [(below,1), ("0.0001875",2), ("0.0001875000000000000000000000001",2)]
        for i,(duration, expected) in enumerate(cases):
            for form in ("string","number"):
                text = json.dumps(score(0,(duration,)))
                if form == "number":
                    text = text.replace('"'+duration+'"', duration)
                self.score.write_text(text)
                out = self.dir / f"boundary-{i}-{form}.wav"
                proc = self.cli("render",self.source,self.score,out)
                self.assertEqual(proc.returncode,0,proc.stderr)
                with wave.open(str(out)) as wav:
                    self.assertEqual(wav.getnframes(),expected)
                self.assertEqual(json.loads(out.with_suffix(".ledger.json").read_text())["output_frames"],expected)
        cumulative = score(0,(".000125",),(below,))
        self.assertEqual(still.compile_score(cumulative,8000,1).ends, [1,2])
        with self.assertRaisesRegex(still.InputError, "4096"):
            still.compile_score(score(0,("1e-999999999",)),8000,1)

    def test_multichannel_integer_widths(self):
        for width in (1,2,3,4):
            with self.subTest(width=width):
                limit = 1 << (8*width-1)
                pairs = [(limit//2,0),(-limit,limit//2)]
                with wave.open(str(self.source),"wb") as w:
                    w.setparams((2,width,8000,0,"NONE","not compressed"))
                    vals = [x+(128 if width==1 else 0) for pair in pairs for x in pair]
                    w.writeframes(b"".join(v.to_bytes(width,"little",signed=width!=1) for v in vals))
                out,info = still.read_pcm(self.source)
                np.testing.assert_allclose(out,[.25,-.25])
                self.assertEqual(info["source_channels"],2)

    def test_invalid_scores_are_actionable(self):
        for raw in [score(-1,(1,)), score(.01,(1,8)), score(0,(".000001",)),
                    score(0,("NaN",)), score(0,(1,),size=8191), score(0,(0,))]:
            with self.subTest(raw=raw), self.assertRaises(still.InputError):
                still.compile_score(raw,16000,1000)
        self.score.write_text("{")
        p = self.cli("render",self.source,self.score,self.out)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("Traceback",p.stderr)
        self.assertFalse(self.out.exists())

    def test_truncated_wave_rejected(self):
        self.source.write_bytes(self.source.read_bytes()[:-2])
        with self.assertRaisesRegex(still.InputError,"truncated"):
            still.read_pcm(self.source)

    def test_damaged_wave_header_rejected(self):
        self.source.write_bytes(b"not a wave")
        p = self.cli("inspect",self.source)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("Traceback",p.stderr)

    def test_reverse_with_subhop_gesture_and_tail_length(self):
        for samples in (1, 10, 256, 257, 1023, 1025):
            with self.subTest(samples=samples):
                phrase=still.compile_score(score(.01,(str(samples/16000),0)),16000,4000)
                y=np.concatenate(list(still.synthesis(np.ones(4000)*.25,phrase,1024)))
                self.assertEqual(len(y),samples)
                self.assertTrue(np.isfinite(y).all())

    def test_marked_attack_controls(self):
        from evidence.attacks import experiment as attack_experiment
        result = attack_experiment(self.dir)
        self.assertTrue(all(result["checks"].values()), result)

    def test_invalid_marker_windows(self):
        valid = dict(id="tap", at_s=.05, radius_s=.001)
        for markers in [None, [valid, valid], [dict(valid,radius_s=0)],
                        [dict(valid,at_s=0)], [dict(valid,radius_s=1.1)],
                        [valid,dict(valid,id="nearby",at_s=.051)]]:
            with self.subTest(markers=markers), self.assertRaises(still.InputError):
                still.compile_score(dict(score(0,(.25,.25)),attacks=markers),16000,4000)

    def test_marked_unit_speed_and_boundaries(self):
        original,_ = still.read_pcm(self.source)
        phrase = still.compile_score(dict(score(0,(.25,.25),size=128),
            attacks=[dict(id="tap",at_s=.10,radius_s=.004)]),16000,4000)
        y = np.concatenate(list(still.synthesis(original,phrase,128)))
        np.testing.assert_allclose(y[128:-128],original[128:-128],atol=2.e-7)
        self.assertEqual(phrase.placements[0]["out_center"],1600)
        # Mid-marker start on a hold has a conditional spectral bed and no one-shot.
        hold = still.compile_score(dict(score(.1,(.001,)),
            attacks=[dict(id="tap",at_s=.1,radius_s=.004)]),16000,4000)
        self.assertEqual(hold.placements,[])
        self.assertEqual(sum(map(len,still.synthesis(original,hold,1024))),16)

    def test_measurement_controls(self):
        result=experiment(self.dir)
        self.assertTrue(all(result["checks"].values()),result)


if __name__=="__main__":
    unittest.main()
