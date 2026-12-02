"""Check material data, independent splits, frozen outputs and the user's audition loop."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import corpus

from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent


class TapTest(unittest.TestCase):
    def test_fold_and_artifacts(self):
        lines = (ROOT/"evidence/final.sha256").read_text().splitlines()
        for line in lines:
            expected,path = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),expected)
        predictions=list(csv.DictReader((ROOT/"evidence/v3/predictions.csv").read_text().splitlines()))
        self.assertEqual(len({r["id"] for r in predictions}),2738)
        folds=json.loads((ROOT/"evidence/v3/folds.json").read_text())
        for fold in folds:
            tr,ts=set(fold["train_dates"]),set(fold["test_dates"])
            self.assertFalse(tr & ts)
            self.assertEqual({r["date"] for r in predictions if int(r["fold"])==fold["fold"]},ts)

    def test_single_audition_does_not_need_annotation_server(self):
        sid = "2015-03-25-00-42-28"
        with tempfile.TemporaryDirectory() as folder, patch.object(corpus, "RemoteZip", side_effect=AssertionError("archive contacted")), patch.object(corpus, "restore_audio") as restore:
            cache = Path(folder)
            corpus.fetch(cache, sid)
        out, row, pcm = restore.call_args.args
        self.assertEqual((out, row["id"]), (cache, sid))
        self.assertTrue(row["url"].endswith(sid + "_denoised_thumb.mp4"))
        self.assertEqual(pcm, "e4890f79c7e039fdad8ef2f3875d37eedfc1abb4ef876db64327c564d7d01e8c")

    def test_feedback_and_protected_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder)
            wav=ROOT/"demo/resonator.wav"
            db=work/"db.sqlite"
            def call(*args):
                return subprocess.run([sys.executable,str(ROOT/"tap.py"),"--state",str(db),*map(str,args)],
                                      capture_output=True,text=True,check=False)
            one=call("teach",wav,"--label","ceramic","--group","synth")
            self.assertEqual(one.returncode,0,one.stderr)
            two=call("teach",wav,"--label","metal","--group","synth")
            self.assertEqual(two.returncode,0,two.stderr)
            r=json.loads(two.stdout)
            self.assertEqual((r["previous_label"],r["known_events"],r["training_replay"]["decision"]),("ceramic",2049,"metal"))
            out=work/"reopen.wav"
            listen=call("listen",r["id"],"--out",out)
            self.assertEqual(listen.returncode,0,listen.stderr)
            rate,pcm=wavfile.read(out)
            self.assertEqual((rate,len(pcm)),(16000,4400))
            alias=work/"db-alias.wav"
            os.link(db,alias)
            original=db.read_bytes()
            for cmd in [("listen",r["id"],"--out",alias),("predict",wav,"--clip",alias)]:
                result=call(*cmd)
                self.assertEqual(result.returncode,2)
                self.assertIn("overwrite",result.stderr)
                self.assertEqual(db.read_bytes(),original)


if __name__=="__main__":
    unittest.main(verbosity=2)
