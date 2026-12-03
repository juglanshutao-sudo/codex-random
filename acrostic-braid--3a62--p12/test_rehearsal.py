from collections import Counter
from copy import deepcopy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import fitz

from braid import check,compose,letters
from letters import EXAMPLES,read
from rehearsal import rehearse


def brute(d,lock_row,rid):
    """Small independent product oracle including all tied minima."""
    groups=[]
    locked={**d["locks"],str(lock_row):rid}
    for i,(a,b) in enumerate(zip(d["head"],d["tail"]),1):
        groups.append([r for r in d["bank"] if (letters(r["text"])[0],letters(r["text"])[-1])==(a,b)
                       and (str(i) not in locked or r["id"]==locked[str(i)])])
    scores={}
    for rs in itertools.product(*groups):
        if len({r["image"] for r in rs})!=len(rs) or len({letters(r["text"]) for r in rs})!=len(rs):
            continue
        usage=Counter(t for r in rs for t in r["tags"])
        if any(usage[t]>cap for t,cap in d["budgets"].items()):
            continue
        ids=tuple(r["id"] for r in rs)
        scores[ids]=sum(a!=b for a,b in zip(d["chosen"],ids))
    return {k for k,v in scores.items() if v==min(scores.values())}


def fixture(costly=False):
    bank=[]
    for i,ch in enumerate("甲乙丙丁"):
        for j in range(2):
            tags=["月"] if (i==0 and j==1) or (i in (1,2) and j==0) else []
            key=f"v{i}{j}"
            image="共用" if costly and (i,j) in ((2,1),(3,0)) else key
            bank.append(dict(id=key,text=f"{ch}行{j}明。",image=image,tags=tags))
    return dict(format="shuang-an/1",title="议稿",head="甲乙丙丁",tail="明明明明",
                chosen=["v00","v10","v20","v30"],locks={},budgets={"月":2},bank=bank,address="",signature="")


class RehearsalTests(unittest.TestCase):
    def test_all_three_keeping_explanations_and_true_uniqueness(self):
        for costly,kind,count in ((False,"equal-cost",2),(True,"higher-cost",1)):
            d=fixture(costly)
            report,new=rehearse(d,1,"v01",1)
            opt={tuple(o["ids"]) for o in report["choices"]}
            self.assertEqual(opt,brute(d,1,"v01"))
            self.assertEqual(count,len(opt))
            self.assertEqual(report["unique"],count==1)
            self.assertEqual(report["minimum_changes"],2)
            detail=report["displacements"][0]
            self.assertEqual(detail["keeping"],kind)
            alt=dict(enumerate(detail["counterexample"]))
            check(new,alt)
            self.assertEqual(alt[detail["row"]-1],detail["previous"])
            self.assertEqual(len(detail["changes_if_kept"]),2+int(costly))
        d=read(EXAMPLES/"south-bank.json")
        d["chosen"][3]="r4b"
        report,new=rehearse(d,1,"r1b",2)
        w=report["displacements"][0]
        self.assertEqual(w["keeping"],"impossible")
        self.assertEqual({r["row"] for r in w["certificate"]["rows"]},{1,4})
        self.assertEqual(set(tuple(o["ids"]) for o in report["choices"]),brute(d,1,"r1b"))
        self.assertEqual(new["chosen"][-1],"r4c")

    def test_ties_truncated_honestly_and_noop(self):
        d=read(EXAMPLES/"south-bank.json")
        d["chosen"][3]="r4b"
        clone=d["bank"][-1]
        for i in range(12):
            d["bank"].append(dict(clone,id=f"new{i}",text=f"岸上第{i}个家。"))
        report,_=rehearse(d,1,"r1b",8)
        self.assertEqual(len(report["choices"]),8)
        self.assertTrue(report["more_than_listed"])
        self.assertFalse(report["unique"])
        r,_=rehearse(d,1,"r1a",1)
        self.assertEqual((r["unique"],r["minimum_changes"],r["displacements"]),(True,0,[]))

    def test_end_to_end_locked_alternate_print_and_atomic_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            d=read(EXAMPLES/"south-bank.json")
            d["chosen"][3]="r4b"
            file=root/"before.json"
            file.write_text(json.dumps(d,ensure_ascii=False))
            before=file.read_bytes()
            def cli(*args):
                return subprocess.run([sys.executable,str(EXAMPLES.parent/"letters.py"),"rehearse",str(file),"1","r1b",*map(str,args)],capture_output=True,text=True)
            for n in (0,3,9):
                self.assertEqual(cli("--pick",n,"--edition",root/"bad").returncode,2)
                self.assertFalse((root/"bad").exists())
            ok=cli("--pick","2","--edition",root/"new")
            self.assertEqual(ok.returncode,0,ok.stderr)
            self.assertEqual(before,file.read_bytes())
            p=root/"new"
            self.assertEqual(read(p/"before.json"),d)
            report=json.loads(ok.stdout)
            self.assertEqual(report,json.loads((p/"rehearsal.json").read_text()))
            check(read(p/"draft.json"),dict(enumerate(report["choices"][1]["ids"])))
            with fitz.open(p/"comparison.pdf") as doc:
                text="".join(pg.get_text() for pg in doc)
                for word in ("改稿对读","连带改行","灯芯","狗","方案 2 种"):
                    self.assertIn(word,text)
            self.assertEqual(cli("--edition",p).returncode,2)
            self.assertEqual(file.read_bytes(),before)
