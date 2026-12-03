import copy
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from build import build
from verify import Invalid, MAX_BYTES, read_document, verify

ROOT = Path(__file__).resolve().parent


def sieve(stop):
    marks = [True] * (stop+1)
    marks[0:2] = [False, False]
    for p in range(2, stop+1):
        if marks[p]:
            for multiple in range(2*p, stop+1, p):
                marks[multiple] = False
    return marks


class ProofTests(unittest.TestCase):
    def test_all_2_through_4096(self):
        flags = sieve(4096)
        for n in range(2, 4097):
            with self.subTest(n=n):
                self.assertEqual(verify(build(n), n), "prime" if flags[n] else "composite")

    def test_examples(self):
        cases = {
            "97": (97, {"trial": 2}), "23": (23, {}), "561": (561, {}),
            "998244353": (998244353, {"trial": 2}),
            "211-limited": (211, {"trial": 2}),
            "97-base-limit": (97, {"trial": 2, "bases": 2})
        }
        for name, (n, args) in cases.items():
            doc = build(n, **args)
            self.assertEqual(doc, json.loads((ROOT/"examples"/(name+".json")).read_text()))
            if doc["status"] == "inconclusive":
                with self.assertRaises(Invalid):
                    verify(doc, n)
            else:
                self.assertEqual(verify(doc, n), doc["status"])
        self.assertEqual(build(97,trial=2)["proof"]["F"], 32)
        self.assertEqual(pow(2,560,561), 1)
        self.assertEqual(build(561)["witness"]["factor"], 3)

    def test_bounds(self):
        self.assertEqual(build(211,trial=2)["reason"], "insufficient-factorization")
        self.assertEqual(build(97,bases=1)["reason"], "witness-limit")
        self.assertEqual(build(23,nodes=1)["reason"], "node-limit")
        self.assertEqual(build(97,hints=[6])["status"], "prime")
        self.assertEqual(build(47,trial=2,hints=[23])["reason"], "child-inconclusive")
        self.assertEqual(verify(build(211,trial=3,hints=[7]), 211), "prime")
        for n, args in [(1,{}), (2**128,{}), (True,{}), (97,{"trial":-1}),
                        (97,{"hints":[7]})]:
            with self.assertRaises(ValueError):
                build(n, **args)

    def test_recursive_receipt(self):
        doc = build(47, trial=10, bases=0, hints=[23])
        self.assertEqual(doc["status"], "inconclusive")
        self.assertEqual(doc["reason"], "child-inconclusive")
        branch = doc
        for child_n in [23, 11, 5]:
            branch = next(x for x in branch["attempted_factors"] if x["q"] == child_n)
        self.assertEqual((branch["reason"], branch["q_without_witness"], branch["bases_tried"]),
                         ("witness-limit", 2, 0))
        self.assertTrue(any("--bases" in step for step in doc["retry"]))
        self.assertEqual(verify(build(47, trial=10, bases=4, hints=[23]), 47), "prime")
        low_nodes = build(23, nodes=2, hints=[11])
        self.assertEqual(low_nodes["reason"], "node-limit")
        self.assertTrue(any(x["q"] == 11 and x["reason"] == "node-limit"
                            for x in low_nodes["attempted_factors"]))
        with self.assertRaises(Invalid):
            verify(doc, 47)

    def test_corruption(self):
        original = build(97)
        def rejected(path, replacement):
            doc = copy.deepcopy(original)
            current = doc
            for key in path[:-1]:
                current = current[key]
            current[path[-1]] = replacement
            with self.subTest(path=path, value=replacement), self.assertRaises(Invalid):
                verify(doc, 97)
        for path, new in [
            (["n"], 98), (["proof","n"], 98), (["proof","F"],64), (["proof","R"],1),
            (["proof","factors",0,"proof"],{"n":3}),(["proof","factors",0,"proof"],{"n":2,"F":1}),
            (["proof","factors",0,"q"],3),(["proof","factors",0,"e"],6),
            (["proof","factors",0,"e"],True),(["proof","factors",0,"a"],2),
            (["proof","factors",0,"a"],97),(["proof","factors"],original["proof"]["factors"]*2),
        ]:
            rejected(path, new)
        under = copy.deepcopy(original)
        under["proof"].update(F=4,R=24)
        under["proof"]["factors"][0]["e"] = 2
        with self.assertRaisesRegex(Invalid, "strict square bound"):
            verify(under,97)
        with self.assertRaisesRegex(Invalid, "target mismatch"):
            verify(original,101)
        with self.assertRaisesRegex(Invalid, "order gcd"):
            verify({"format":"prime-affidavit/1","n":561,"status":"prime","proof":{
                "n":561,"F":80,"R":7,"factors":[
                    {"q":2,"e":4,"a":2,"proof":{"n":2}},
                    {"q":5,"e":1,"a":2,"proof":build(5)["proof"]}]}},561)
        false_leaf = build(23)
        false_leaf["proof"]["factors"][-1]["proof"] = {"n":11}
        with self.assertRaisesRegex(Invalid, "expected fields"):
            verify(false_leaf,23)

    def test_witnesses(self):
        def comp(n, witness):
            return {"n":n,"status":"composite","format":"prime-affidavit/1","witness":witness}
        self.assertEqual(verify(comp(15,{"fermat_base":2}),15), "composite")
        for n,w in [(561,{"fermat_base":2}), (15,{"factor":4}), (15,{"factor":15})]:
            with self.assertRaises(Invalid):
                verify(comp(n,w),n)

    def test_isolated_verifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            for source in [ROOT/"verify.py",ROOT/"examples"/"998244353.json"]:
                shutil.copy(source,tmp)
            result = subprocess.run([sys.executable,"-I","verify.py","998244353","998244353.json"],
                                    cwd=tmp,text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout.strip(),"Verified prime 998244353")

    def test_recursive_hints(self):
        rows = json.loads((ROOT/"examples"/"chain-hints.json").read_text())
        n = rows[0][0]
        self.assertEqual(build(n, trial=2, factor_hints=rows[:1])["status"], "inconclusive")
        self.assertEqual(build(n, trial=2, nodes=7, factor_hints=rows)["status"], "inconclusive")
        self.assertEqual(verify(build(n, trial=2, nodes=8, factor_hints=rows), n), "prime")
        # The same parent/factor pair can be proposed more than once without duplicating edges.
        self.assertEqual(build(n, trial=2, factor_hints=rows+[rows[0]]),
                         build(n, trial=2, factor_hints=rows))
        for invalid in [None, {}, [3], [[65537, False]], [[65537, 3]], [[n+1, 2]], rows*22]:
            with self.assertRaises(ValueError):
                build(n, factor_hints=invalid)
        rows[-1][1] *= 2
        failed = build(n, trial=2, factor_hints=rows)
        self.assertEqual(failed["status"], "inconclusive")
        branch = failed
        for _, q in rows:
            branch = next(x for x in branch["attempted_factors"] if x["q"] == q)
        self.assertEqual(branch["witness"], {"factor":2})

    def test_hints_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory)/"hints.json"
            for data, message in [(b"[[23,5]]", "does not divide"), (b"{", "Expecting"),
                                  (b" "*32769, "32 KiB")]:
                file.write_bytes(data)
                res = subprocess.run([sys.executable, str(ROOT/"build.py"), "47", "--hints", str(file)],
                                     text=True, capture_output=True)
                self.assertEqual(res.returncode, 2)
                self.assertIn(message, res.stderr)
                self.assertEqual(res.stdout, "")

    def test_parser(self):
        for data in [b'{"n":2,"n":3}', b'X'*(MAX_BYTES+1), b'\xff']:
            with self.assertRaises(ValueError):
                read_document(io.BytesIO(data))


if __name__ == "__main__":
    unittest.main()
