from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
from shutil import copy2
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from audit import audit, decode, Invalid
from cord import solve


def make(data,budget):
    raw = json.dumps(data,ensure_ascii=False).encode()
    proof = {"format":"cord-partition/1","source_sha256":hashlib.sha256(raw).hexdigest()}
    receipt = json.loads(json.dumps(solve(data,budget,proof=proof),default=str))
    audit(raw,receipt,proof)
    return raw,receipt,proof


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.raw = Path("examples/hem.json").read_bytes()
        self.report = decode(Path("examples/hem.receipt.json").read_bytes())
        self.proof = decode(Path("examples/hem.proof.json").read_bytes())

    def test_historical_receipt_standalone(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            for p in ["audit.py","examples/hem.json","examples/hem.receipt.json","examples/hem.proof.json"]:
                copy2(p,dest/Path(p).name)
            result = subprocess.run([sys.executable,"-I","audit.py","hem.json","hem.receipt.json","hem.proof.json"],
                                    cwd=dest,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout),dict(verified=True,leaves=378,stations=9))
            proof_file = dest/"hem.proof.json"
            proof_file.write_text("{}")
            failed = subprocess.run([sys.executable,"-I","audit.py","hem.json","hem.receipt.json","hem.proof.json"],
                                    cwd=dest,capture_output=True)
            self.assertEqual(failed.returncode,2)
            self.assertIn("核验失败",failed.stderr.decode())

    def test_forged_receipt(self):
        cases = [
            (["stations",1,"parameters",0,"t",0],"0"),
            (["stations",1,"witness","t"],"1"),
            (["stations",1,"witness","prefix",1],"1"),
            (["stations",1,"bbox",2],"0"),
            (["stations",1,"witness","point",1],"0"),
            (["stations",1,"diameter_upper"],"0"),
            (["stations",1,"witness","residual_upper"],"0"),
            (["stations",8,"status"],"certified"),
            (["total",1],"140"),
            (["leaves"],True),
            (["stations",1,"distance"],"21"),
        ]
        for path,wrong in cases:
            with self.subTest(path=path):
                bad = deepcopy(self.report)
                where = bad
                for key in path[:-1]:
                    where = where[key]
                self.assertNotEqual(where[path[-1]],wrong)
                where[path[-1]] = wrong
                with self.assertRaisesRegex(Invalid,r"receipt\."):
                    audit(self.raw,bad,self.proof)

    def test_forged_partition(self):
        for kind in ("unsorted","truncated","deep","empty","budget"):
            bad = deepcopy(self.proof)
            row = bad["final_depths"][0]
            if kind=="unsorted":
                # Move a large tile after its neighboring smaller tile.
                pair = next(i for i in range(len(row)-1) if row[i]!=row[i+1])
                row[pair],row[pair+1] = row[pair+1],row[pair]
            elif kind=="truncated":
                row.pop()
            elif kind=="deep":
                row[0] = 65537
            elif kind=="empty":
                row.clear()
            else:
                row.extend([1]*4096)
            with self.subTest(kind=kind), self.assertRaises(Invalid):
                audit(self.raw,self.report,bad)
        with self.assertRaisesRegex(Invalid,"源文件"):
            audit(self.raw+b" ",self.report,self.proof)

    def test_scales_and_failure_status(self):
        for scale in (F(1,10**24),F(1),F(10**24)):
            path = [[3,-1],[-1,1],[-1,-1],[3,1]]
            curve = [[str(scale*x),str(scale*y)] for x,y in path]
            stations = [str(scale*d) for d in [-1,0,1,7,12]]
            data = dict(unit="u",segments=[curve],stations=stations,tolerance=str(scale/1000))
            with self.subTest(scale=scale):
                _,coarse,_ = make(data,1)
                self.assertEqual([s["status"] for s in coarse["stations"]],
                                 ["out_of_range","certified","coarse","existence_unresolved","out_of_range"])
                _,fine,_ = make(data,4096)
                self.assertEqual([s["status"] for s in fine["stations"]],
                                 ["out_of_range","certified","certified","out_of_range","out_of_range"])

    def test_plateau_boundaries(self):
        line = [[0,0],[0,0],[0,0],[8,0]]
        zero = [[8,0]]*4
        data = dict(unit="u",segments=[line,zero,[[8,0],[9,0],[10,0],[11,0]]],
                    stations=[0,8,11,12],tolerance="1/100")
        _,r,_ = make(data,32)
        self.assertEqual([e["t"] for e in r["stations"][1]["parameters"]],
                         [["1","1"],["0","1"],["0","0"]])

    def test_ambiguous_source(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"ambiguous.json"
            p.write_bytes(self.raw.replace(b'"unit":',b'"unit":"cm","unit":'))
            result = subprocess.run([sys.executable,"-B","cord.py",p],capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("字段重复",result.stderr.decode())

    def test_proof_path_is_protected(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)/"both"
            result = subprocess.run([sys.executable,"-B","cord.py","examples/hem.json","--json",dest,"--proof",dest],
                                    capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertFalse(dest.exists())
