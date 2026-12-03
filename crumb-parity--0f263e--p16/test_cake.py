from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from audit import audit
from model import Cake, PEOPLE, exact, read_json
from protocol import allocate

ROOT = Path(__file__).resolve().parent


def profile(rows, grid=None, prefs=None):
    return Cake.parse({"density": dict(zip(PEOPLE, rows)), "bounds": grid or [0, "1/3", "2/3", 1],
                       "tie_order": prefs or {}})


def inspect_cells(cake, cert):
    """Independent midpoint oracle over the common refinement, including native breakpoints."""
    bundles = {p: [tuple(map(F, part["span"])) for part in cert["allocation"][p]] for p in PEOPLE}
    marks = sorted(set(cake.grid).union(x for spans in bundles.values() for ab in spans for x in ab))
    sums = {p: {q: F(0) for q in PEOPLE} for p in PEOPLE}
    for a, b in zip(marks, marks[1:]):
        mid = (a+b)/2
        owners = [p for p in PEOPLE for l, r in bundles[p] if l < mid < r]
        assert len(owners) == 1
        cell = next(i for i, right in enumerate(cake.grid[1:]) if mid < right)
        for p in PEOPLE:
            sums[p][owners[0]] += (b-a)*cake.densities[p][cell]
    assert all(sums[p][p] >= sums[p][q] == F(cert["values"][p][q]) for p in PEOPLE for q in PEOPLE)


class CakeTests(unittest.TestCase):
    def test_known_witness(self):
        c = Cake.parse(read_json(ROOT / "examples/workshop.json"))
        result = allocate(c)
        self.assertEqual(result, read_json(ROOT / "examples/workshop.cert.json"))
        self.assertEqual(result["events"][1]["cut"], "1/6")
        self.assertEqual(result["events"][5]["cuts"], ["2/9", "5/18"])
        self.assertEqual(result["values"]["C"], {"A": "2/3", "B": "2/3", "C": "4/3"})
        audit(c, result)

    def test_forced_zero_tail(self):
        c = Cake.parse(read_json(ROOT / "examples/zero-tail.json"))
        s = allocate(c)
        self.assertEqual([s["events"][3][k] for k in ("piece","rule")], ["M1","mandatory"])
        self.assertEqual([s["events"][5][k] for k in ("actor","target","cuts")], ["C","0",["2/9","5/18"]])
        audit(c, s)

    def test_exact_tie_and_true_near_tie(self):
        c = Cake.parse(read_json(ROOT / "examples/tied-main.json"))
        s = allocate(c)
        self.assertEqual(len(s["events"]), 5)
        self.assertEqual([s["events"][i]["piece"] for i in (2,3,4)], ["M3","M2","M1"])
        tiny = profile([[1]*3, ["1.0001",1,0],[3,0,0]])
        ledger = allocate(tiny)
        self.assertEqual(ledger["events"][1]["cut"], "10000/30003")
        audit(tiny, ledger)

    def test_zero_prefix_and_leftmost_plateau(self):
        c = profile([[1,1,1],[3,0,0],[1,1,1]])
        s = allocate(c)
        self.assertEqual(s["events"][1]["cut"], "0")
        self.assertEqual(s["allocation"]["B"][0]["span"], ["0","0"])
        audit(c, s)
        c = profile([[1,0,2]]*3)
        s = allocate(c)
        self.assertEqual(s["events"][0]["cuts"][0],"1/3")
        s["events"][0]["cuts"][0]="1/2"
        with self.assertRaisesRegex(ValueError, "leftmost"):
            audit(c, s)

    def test_corruption(self):
        c = Cake.parse(read_json(ROOT / "examples/workshop.json"))
        good = allocate(c)
        for fields, new in [
            (["events",0,"cuts",0],"1/4"),(["events",1,"cut"],"1/4"),
            (["events",2,"maximizers"],["M2"]),(["events",6,"piece"],"T1"),
            (["events",5,"actor"],"A"),(["events",7,"rule"],"mandatory"),
            (["values","C","B"],"9"),(["allocation","A",0,"span",0],"0"),
            (["profile_sha256"],"0"*64),(["events"],good["events"]+[None]),
        ]:
            with self.subTest(fields=fields):
                s = deepcopy(good)
                field = s
                for key in fields[:-1]:
                    field = field[key]
                field[fields[-1]] = new
                with self.assertRaises(ValueError):
                    audit(c, s)

    def test_exhaustive_two_cells(self):
        branches = set()
        for six in product((0,1,2), repeat=6):
            c = profile([list(six[:2]), list(six[2:4]), list(six[4:])],
                        [0,"2/5",1])
            s = allocate(c)
            audit(c,s)
            inspect_cells(c,s)
            branches.add(s["events"][3]["rule"])
        self.assertEqual(branches,{"mandatory","favorite"})

    def test_seeded_multi_cell_profiles(self):
        rng = random.Random(641029)
        for _ in range(220):
            n = rng.randint(2,8)
            grid = [0,*[str(F(i,40)) for i in sorted(rng.sample(range(1,40),n-1))],1]
            rows = [[str(F(rng.randrange(8),rng.choice([1,2,3,8]))) for _ in range(n)] for _ in PEOPLE]
            prefs = {p:{ph:rng.sample([1,2,3],3) for ph in ("main","tail")} for p in PEOPLE}
            c = profile(rows, grid, prefs)
            s = allocate(c)
            audit(c,s)
            inspect_cells(c,s)

    def test_invalid_inputs(self):
        for bad in [True, 0.5, "1/0", "3/2/1", {}, []]:
            with self.assertRaises(ValueError):
                exact(bad)
        for bad in [
            {"bounds":[0,1,1],"density":{}},
            {"bounds":[0,1],"density":{"A":[1],"B":[1],"C":[-1]}},
            {"bounds":[0,1],"density":{"A":[1],"B":[1],"C":[1]},"tie_order":{"C":{"tail":[1,1,3]}}},
        ]:
            with self.assertRaises(ValueError):
                Cake.parse(bad)

    def test_cli_entry(self):
        with tempfile.TemporaryDirectory() as td:
            source = ROOT / "examples/workshop.json"
            output = Path(td) / "result.json"
            command = [sys.executable, str(ROOT/"cake.py")]
            subprocess.run([*command,"divide",source,"-o",output], check=True)
            self.assertIn("9 exact",subprocess.check_output([*command,"verify",source,output],text=True))
            self.assertIn("C takes T3",subprocess.check_output([*command,"replay",source,output,"--step","7"],text=True))
            bad = subprocess.run([*command,"replay",source,output,"--step","10"],capture_output=True)
            self.assertEqual(bad.returncode,2)
            self.assertNotIn(b"Traceback",bad.stderr)


if __name__ == "__main__":
    unittest.main()
