"""Independent direct-substitution oracle and transcript/CLI boundary checks."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from algebra import recover, recurrence

ROOT = Path(__file__).resolve().parent
def load(name):
    return json.loads((ROOT/"examples"/(name+".json")).read_text())

def sheet(p, g, lo, hi, budget, ys, hold=()):
    return dict(p=p, g=g, exponents=[lo,hi], max_terms=budget,
                train=[[pow(g,k,p),y] for k,y in enumerate(ys)], holdout=list(hold))


class Checks(unittest.TestCase):
    def test_entire_dictionary_and_all_training_vectors(self):
        # Enumerate 625 vectors, including non-model observations.
        dictionary = {}
        xs = [1,2,4,3]
        for coefficients in itertools.product(range(5), repeat=4):
            if sum(c!=0 for c in coefficients) > 2:
                continue
            ys = tuple(sum(c*x**e for e,c in enumerate(coefficients))%5 for x in xs)
            self.assertNotIn(ys,dictionary)
            dictionary[ys] = coefficients
        self.assertEqual(len(dictionary),113)
        for ys in itertools.product(range(5), repeat=4):
            result = recover(sheet(5,2,0,3,2,ys))
            if ys not in dictionary:
                self.assertEqual(result["status"],"inconsistent_training")
                continue
            terms = {term["exponent"]:term["coefficient"] for term in result["terms"]}
            self.assertEqual(tuple(terms.get(i,0) for i in range(4)),dictionary[ys])
            self.assertEqual(result["status"],"training_only")
        print("  GF(5): 113 distinct model signatures recovered; 512 impossible signatures rejected.")

    def test_first_zero_and_inclusive_order(self):
        # x^6-x^1 over GF(7), with [1,6] spanning one complete orbit.
        xs = [1,3,2,6]
        ys = [(x**6-x)%7 for x in xs]
        self.assertEqual(ys[0],0)
        data = sheet(7,3,1,6,2,ys,[[0,0],[4,(4**6-4)%7]])
        output = recover(data)
        self.assertEqual(output["status"], "checked")
        self.assertEqual([(t["exponent"],t["coefficient"]) for t in output["terms"]],[(1,6),(6,1)])
        data["exponents"] = [1,7]
        self.assertEqual(recover(data)["collision"]["exponents"],[1,7])

    def test_sage_reference_and_smallest_field(self):
        self.assertEqual(recurrence([1,5,1,5],7),[1,0,6])
        self.assertEqual(recover(sheet(2,1,0,0,1,[1,1],[[0,1]]))["status"],"checked")
        self.assertEqual(recover(sheet(2,1,0,2,0,[],[[0,1]]))["status"],"holdout_mismatch")
        self.assertEqual(recover(sheet(7,3,0,3,1,[2]))["status"],"short_training")
        self.assertEqual(recover(sheet(7,3,0,3,1,[2,2,5]))["status"],"inconsistent_training")

    def test_held_data_separation(self):
        good = recover(load("observations"))
        bad = recover(load("one-changed"))
        self.assertEqual(good["status"],"checked")
        self.assertEqual(bad["status"],"holdout_mismatch")
        self.assertEqual(good["terms"],bad["terms"])
        self.assertEqual([r["residual"] for r in bad["holdout_check"]],[0,0,1])
        over = recover(load("over-budget"))
        self.assertEqual(over["terms"],[dict(exponent=0,root=1,coefficient=2)])
        self.assertEqual(over["status"],"holdout_mismatch")

    def test_cli(self):
        def call(*args, data=None):
            return subprocess.run([sys.executable,str(ROOT/"probe.py"),*args],text=True,input=data,capture_output=True)
        def solve(data):
            return call("recover","-","--json",data=json.dumps(data))
        args = ("plan","--p","29","--g","2","--exponents","0","20","--max-terms","3","--holdout","0","7","5")
        plan = call(*args)
        self.assertEqual(plan.returncode,0,plan.stderr)
        self.assertTrue(all(y is None for x,y in json.loads(plan.stdout)["train"]))
        for name, expected in (("observations",0),("one-changed",1),("alias",1)):
            self.assertEqual(solve(load(name)).returncode, expected)
        base = load("observations")
        for changes in ({"p":9},{"g":False},{"holdout":[[1,4]]},{"holdout":[[0,4],[0,4]]},
                        {"train":[[2,4]]},{"train":[[1,-1]]},{"exponents":[4,-1]},{"oops":1}):
            bad = solve(base|changes)
            self.assertEqual(bad.returncode,2,bad.stdout)
            self.assertNotIn("Traceback",bad.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
