import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SavedReview(unittest.TestCase):
    def call(self,*args):
        return subprocess.run([sys.executable,"-B","cli.py",*map(str,args)],capture_output=True,text=True)

    def test_score_rejects_bad_order_and_forged_segment(self):
        original=json.loads(Path("examples/corrected.json").read_text())
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"result"
            for mode in ("reverse","edit","drop","float"):
                obj=copy.deepcopy(original)
                if mode=="reverse":
                    obj["links"].reverse()
                if mode=="edit":
                    obj["links"][0]["source"][0]="different line"
                if mode=="drop":
                    obj["links"].pop()
                if mode=="float":
                    obj["links"][0]["span"][0]=0.
                path.write_text(json.dumps(obj))
                p=self.call("score",path,"data/dev.json","1SA-1")
                self.assertEqual(p.returncode,2, mode)

    def test_renamed_training_document_is_rejected(self):
        train=json.loads(Path("data/train.json").read_text())
        ent=train[0]
        ent["id"]="alias"
        for link in ent["links"]:
            link["ref"]="changed"
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"alias"
            model=Path(td)/"model"
            path.write_text(json.dumps([ent]))
            self.assertEqual(self.call("train","data/train.json","-o",model).returncode,0)
            p=self.call("evaluate",model,path)
            self.assertEqual(p.returncode,2,p.stdout)
