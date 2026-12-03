import copy
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from checker import verify
from engine import new, advance


def solve(c,p,e,budget=1):
    return advance(new({"coefficients":c,"prime":p,"exponent":e},strategy="auto"), budget)


class CoverTest(unittest.TestCase):
    def test_exact_upper_limit_and_finite_death(self):
        p,e=251,128
        m=p**e
        for c,expected,last in [([0],m,None),([-2*m],m,None),([m,2*m],m,None),
                                ([p**(e-1)],0,e),([-p**(e-1),3*m],0,e)]:
            initial=solve(c,p,e,0)
            self.assertEqual(verify(initial),"partial")
            full=advance(initial,1)
            self.assertEqual(verify(full),"complete")
            self.assertEqual(full["root_count"],expected)
            self.assertEqual(full["coverage"]["first_empty_level"],last)
            self.assertLess(len(json.dumps(full)),3500)
            self.assertEqual(advance(full,777),solve(c,p,e))
            self.assertEqual(full["families"], [[0,1,m]] if expected else [])

    def test_integer_valued_identity_and_nonconstant_fallback(self):
        # 2*x*(x-1) is zero mod 4 although its variable coefficients are not.
        s=solve([0,-2,2],2,2)
        self.assertEqual(verify(s),"complete")
        self.assertEqual(s["root_count"],4)
        f=solve([0,-1,1],2,2,99)
        self.assertEqual(verify(f),"complete")
        self.assertEqual(sorted(a+i*d for a,d,n in f["families"] for i in range(n)),[0,1])

    def test_forged_digit_count_input_and_status_are_rejected(self):
        genuine=solve([0],3,8)
        alterations=[lambda s:s.update(root_count=3**8-1),
                     lambda s:s["problem"].update(coefficients=[0,0,1]),
                     lambda s:s["coverage"].update(residue=True),
                     lambda s:s["coverage"].update(first_empty_level=1),
                     lambda s:s["families"][0].__setitem__(1,2),
                     lambda s:s.update(status="partial")]
        for change in alterations:
            fake=copy.deepcopy(genuine)
            change(fake)
            with self.assertRaises(ValueError):
                verify(fake)

    def test_export_compact_certificate_and_old_checkpoint(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
            dest=Path(folder)
            def run(*args):
                proc=subprocess.run([sys.executable,"-B","orchard.py",*args],text=True,capture_output=True)
                self.assertEqual(proc.returncode,0,proc.stderr)
                return proc.stdout
            compact=dest/"covered.json"
            run("solve","examples/deep-zero.json","-o",compact,"--budget","1")
            self.assertEqual(json.loads(run("count",compact))["lower"],251**120)
            run("export",compact,"--layout","families","-o",dest/"families.csv")
            # 先用中等规模触发自动选择，避免旧实现真的尝试写 251**120 行。
            modest=dest/"modest.json"
            modest.write_text(json.dumps({"coefficients":[0],"prime":2,"exponent":20}))
            modest_cert=dest/"modest-proof.json"
            run("solve",modest,"-o",modest_cert)
            automatic=dest/"auto.csv"
            run("export",modest_cert,"-o",automatic)
            self.assertLess(automatic.stat().st_size,100)
            self.assertEqual(automatic.read_text().splitlines()[0],"modulus,first,step,count")
            with (dest/"families.csv").open() as handle:
                rows=list(csv.DictReader(handle))
            self.assertEqual(len(rows),1)
            self.assertEqual([int(rows[0][key]) for key in ("modulus","first","step","count")],
                             [251**120,0,1,251**120])
            run("resume","evidence/singular.partial.json","--budget","3","-o",dest/"old.json")
            self.assertEqual((dest/"old.json").read_bytes(),Path("evidence/singular.complete.json").read_bytes())
