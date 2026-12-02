import hashlib
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from foley import compile_score, plan, render, ScoreError

def score(rows):
    return {"title":"Test","seed":1,"cues":rows}

def cue(cid, **options):
    return dict(id=cid, voice="foot",ms=70,**options)

class Studio(unittest.TestCase):
    def test_forward_ref(self):
        spec=score([cue("next",**{"from":"bed.end","offset":-20}),cue("bed",at=10)])
        a,b=plan(spec)
        self.assertEqual((a["start_frame"],b["start_frame"],b["end_frame"]), (240,1440,3120))
        self.assertEqual(render(spec),render(score(spec["cues"][::-1])))
    def test_errors(self):
        for rows in ([cue("x",**{"from":"x.end"})],[cue("x",**{"from":"z.end"})],
                     [cue("x",at=0),cue("x",at=0)],[cue("x",at=60000)],
                     [cue("x",at=0,pan=float("nan"))]):
            with self.subTest(rows=rows),self.assertRaises(ScoreError):
                plan(score(rows))
    def test_mix_and_pan(self):
        pcm,s=render(score([cue("x",at=0,pan=-1)]))
        data=list(struct.iter_unpack("<hh",pcm))
        self.assertEqual(max(abs(r) for _,r in data),0)
        self.assertGreater(max(abs(l) for l,_ in data),1000)
        pcm,s=render(score([cue("x"+str(i),at=0,gain=2) for i in range(16)]))
        self.assertLess(s["master_gain"],1)
        self.assertLessEqual(max(abs(i[0]) for i in struct.iter_unpack("<h",pcm)),round(.94*32767))
    def test_bundles(self):
        for path in Path("scores").glob("*.json"):
            with tempfile.TemporaryDirectory() as d:
                out=Path(d)/"take"
                sheet=compile_score(path,out)
                with wave.open(str(out/"master.wav"),"rb") as f:
                    self.assertEqual(f.getnchannels(),2)
                    self.assertEqual(f.getframerate(),24000)
                    self.assertEqual(f.getnframes(),sheet["frames"])
                    pcm=f.readframes(f.getnframes())
                self.assertEqual(hashlib.sha256(pcm).hexdigest(),sheet["pcm_sha256"])
                self.assertEqual((out/"score.json").read_bytes(),path.read_bytes())
                with self.assertRaises(ScoreError):compile_score(path,out)
