import contextlib
import hashlib
import io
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

    def test_measurement_controls(self):
        result=experiment(self.dir)
        self.assertTrue(all(result["checks"].values()),result)


if __name__=="__main__":
    unittest.main()
