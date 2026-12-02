import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from alignment import decode, parameters
from score_step import corrected, read, review_text

ROOT = Path(__file__).resolve().parent


class ReviewIntegrity(unittest.TestCase):
    def test_same_length_different_take_score_or_performance_is_rejected(self):
        rec = read(ROOT/"examples/rehearsal.json")
        result = decode(rec, parameters(read(ROOT/"examples/model.json")))
        ledger = review_text(rec, result)
        for changed in [dict(take="studio"), dict(piece="other piece"),
                        dict(score=[[p+1,t] for p,t in rec["score"]]),
                        dict(performance=[[p,t*10+2] for p,t in rec["performance"]])]:
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError,"different"):
                corrected({**rec, **changed}, ledger)
        self.assertEqual(corrected(rec,ledger)["path"],result["path"])
        with self.assertRaisesRegex(ValueError,"unbound"):
            corrected(rec,ledger.split("\n",1)[1])

    def test_all_output_input_aliases_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ["train.json","model.json","rehearsal.json","rehearsal-corrected.tsv"]:
                shutil.copy(ROOT/"examples"/name,base/name)
            commands = [
                (["train","train.json","--epochs","1","-o"],["train.json"]),
                (["align","rehearsal.json","--model","model.json","--review"],["rehearsal.json","model.json"]),
                (["correct","rehearsal.json","rehearsal-corrected.tsv","-o"],["rehearsal.json","rehearsal-corrected.tsv"]),
            ]
            for cmd, inputs in commands:
                for name in inputs:
                    source = base/name
                    original = source.read_bytes()
                    for which in ["same","symlink","hardlink"]:
                        dest = source if which == "same" else base/"alias"
                        if which == "symlink": dest.symlink_to(source)
                        if which == "hardlink": os.link(source,dest)
                        with self.subTest(cmd=cmd,name=name,alias=which):
                            p = subprocess.run([sys.executable,str(ROOT/"score_step.py"),*cmd,str(dest)],cwd=base,capture_output=True)
                            self.assertEqual(p.returncode,2)
                            self.assertIn(b"aliases an input",p.stderr)
                            self.assertEqual(source.read_bytes(),original)
                        if dest != source: dest.unlink()
                p = subprocess.run([sys.executable,str(ROOT/"score_step.py"),*cmd,"fresh"],cwd=base,capture_output=True)
                self.assertEqual(p.returncode,0,p.stderr)
                self.assertGreater((base/"fresh").stat().st_size,0)
                (base/"fresh").unlink()
