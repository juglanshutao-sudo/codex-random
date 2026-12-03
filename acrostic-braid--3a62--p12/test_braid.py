from collections import Counter
from copy import deepcopy
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from braid import DraftError, SearchLimit, check, compose, domains, letters, validate, witness
from letters import EXAMPLES, read


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.d=read(EXAMPLES/"south-bank.json")

    def test_three_works(self):
        for path in EXAMPLES.glob("*.json"):
            d=read(path)
            found=compose(d)
            self.assertEqual([found[i] for i in sorted(found)],d["chosen"])
            self.assertEqual(check(d,found)["head"],d["head"])

    def test_exact_solver_against_81_manual_candidate_products_per_letter(self):
        for path in EXAMPLES.glob("*.json"):
            d=read(path)
            for limit in (0,1,2):
                d["budgets"][next(iter(d["budgets"]))]=limit
                feasible=[]
                for lines in itertools.product(*domains(d)):
                    totals=Counter(t for r in lines for t in r["tags"])
                    if len({x["image"] for x in lines}) != len(lines):
                        continue
                    if all(totals[k]<=v for k,v in d["budgets"].items()):
                        feasible.append(sum(r["id"]!=p for r,p in zip(lines,d["chosen"])))
                result=compose(d)
                self.assertEqual(bool(feasible),result is not None)
                if feasible:
                    self.assertEqual(min(feasible),sum(result[i]!=p for i,p in enumerate(d["chosen"])))

    def test_nonlocal_repair_and_ties(self):
        self.d["chosen"][3]="r4b"
        self.d["locks"]["1"]="r1b"
        sol=compose(self.d)
        self.assertEqual(sol,{0:"r1b",1:"r2a",2:"r3a",3:"r4a"})
        self.d["bank"].reverse()
        self.assertEqual(sol,compose(self.d))

    def test_core_is_irreducible(self):
        self.d["locks"]={"1":"r1b","4":"r4b"}
        core=[r["row"]-1 for r in witness(self.d)["rows"]]
        self.assertIsNone(compose(self.d,core))
        for i in core:
            self.assertIsNotNone(compose(self.d,[j for j in core if j!=i]))

    def test_no_repeated_line_even_with_two_images(self):
        d=self.d
        d.update(head="我我",tail="等等",chosen=[None,None],locks={},budgets={})
        r=deepcopy(d["bank"][0])
        r.update(id="other",text=r["text"].rstrip("。")+"！",image="other")
        d["bank"]=[d["bank"][0],r]
        self.assertIsNone(compose(d))

    def test_unicode_invalid_and_search_limit(self):
        self.assertEqual(letters("「月，亮！」"),"月亮")
        with self.assertRaises(SearchLimit):
            compose(self.d,node_limit=1)
        for value in (True,-1,18,"1"):
            d=deepcopy(self.d)
            d["budgets"]["火"]=value
            with self.assertRaises(DraftError):
                validate(d)

    def test_cli_from_blank_save_reopen_and_failure_atomicity(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"letter.json"
            def cli(cmd,*args,expected=0):
                r=subprocess.run([sys.executable,str(EXAMPLES.parent/"letters.py"),cmd,str(path),*args],
                                 text=True,capture_output=True)
                self.assertEqual(r.returncode,expected,(r.stdout,r.stderr))
                return r
            cli("new","--from","blank","--head","夜夜","--tail","明明")
            w=json.loads(cli("show",expected=3).stderr)
            self.assertEqual(len(w["rows"]),1)
            cli("write","a","夜深孤盏明。","灯","光")
            cli("write","b","夜雪透帘明。","雪","光")
            cli("pin","1","b")
            before=path.read_bytes()
            cli("pin","2","b",expected=3)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(json.loads(cli("options","1").stdout)["options"][0]["id"],"b")
            cli("export",tmp+"/print","--text-only")
            self.assertEqual(read(Path(tmp)/"print"/"draft.json"),read(path))
            cli("export",tmp+"/print","--text-only",expected=2)
            cli("unpin","1")
            cli("budget","光","1")
            self.assertIn("预算",cli("show",expected=3).stderr)
            cli("budget","光","off")
            cli("messages","春","归")
            cli("write","c","春江送小舟归。","船")
            self.assertIn("小舟",cli("solve").stdout)
            cli("messages","春","归来",expected=2)
            cli("options","0",expected=2)
            cli("new",expected=2)


if __name__=="__main__":
    unittest.main()
