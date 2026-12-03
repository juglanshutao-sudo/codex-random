import copy
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wedge
import oracle


def form(key, space, terms):
    return dict(id=key, op="form", space=space, terms=terms)


def times(key, a, b):
    return dict(id=key, op="wedge", left=a, right=b)


def pull(key, mapname, arg):
    return dict(id=key, op="pullback", map=mapname, input=arg)


def grade(key, arg, k):
    return dict(id=key, op="grade", input=arg, degree=k)


def plus(key, a, b):
    return dict(id=key, op="add", left=a, right=b)


def notebook(spaces, cells, maps=None):
    return dict(spaces=spaces, cells=cells, maps=maps or {})


def linear(fr, to, matrix):
    return {"from": fr, "to": to, "matrix": matrix}


def tested(book):
    report = wedge.run(book)
    oracle.check(book, report)
    return {cell["id"]: cell for cell in report["cells"]}


class NotebookTests(unittest.TestCase):
    def test_hand_calculation(self):
        book = json.loads((ROOT / "examples/surface.json").read_text())
        result = tested(book)
        self.assertEqual(result["surface_area"]["terms"], [["5/4", ["du", "dv"]]])
        self.assertEqual(result["on_line"]["terms"], [["2/3", []]])
        sums = [e for e in result["area"]["trace"] if e.get("blade") == ["dx", "dy"]]
        self.assertEqual([(e["before"], e["delta"], e["after"]) for e in sums],
                         [("0", "1", "1"), ("1", "-1", "0")])

    def test_all_minors(self):
        rng = random.Random(487014)
        for m in range(6):
            for n in range(6):
                target = [f"x{i}" for i in range(m)]
                domain = [f"s{j}" for j in range(n)]
                rows = [[str(Q(rng.randint(-3, 3), rng.randint(1, 4))) for _ in domain]
                        for _ in target]
                cells = []
                for k in range(m+1):
                    for idx, word in enumerate(combinations(target, k)):
                        key = f"g{k}_{idx}"
                        cells.extend([form(key, "V", [[1, list(word)]]),
                                      pull("p"+key, "A", key)])
                tested(notebook({"U": domain, "V": target}, cells, {"A": linear("U","V",rows)}))

    def test_algebra_laws(self):
        rng = random.Random(1401)
        basis = list("xyzw")
        for _ in range(36):
            degrees = [rng.randrange(4) for _ in range(2)]
            def random_terms(k):
                return [[str(Q(rng.randint(-3, 3), rng.randint(1, 4))), list(word)]
                        for word in combinations(basis, k)]
            cells = [form("a","V",random_terms(degrees[0])),
                     form("b","V",random_terms(degrees[1])),
                     form("c","V",random_terms(1)), form("unit","V",[[1,[]]]),
                     times("ab","a","b"), times("ba","b","a"), times("bc","b","c"),
                     times("left","ab","c"), times("right","a","bc"),
                     times("ac","a","c"), plus("sum","b","c"),
                     times("dist","a","sum"), plus("pieces","ab","ac"),
                     times("unital","unit","a"), times("square","c","c")]
            r = tested(notebook({"V":basis}, cells))
            self.assertEqual(r["unital"]["terms"], r["a"]["terms"])
            self.assertEqual(r["left"]["terms"], r["right"]["terms"])
            self.assertEqual(r["dist"]["terms"], r["pieces"]["terms"])
            self.assertEqual(r["square"]["terms"], [])
            parity = (-1)**(degrees[0]*degrees[1])
            self.assertEqual(r["ab"]["terms"], [[str(parity*Q(q)), w] for q,w in r["ba"]["terms"]])

    def test_composition_and_naturality(self):
        a = [[1,2,3], [3,-1,2], [0,4,0], [-2,1,3]]
        b = [[1,0], [-2,2], [1,-3]]
        ab = [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]
        maps = {"A":linear("U","V",a), "B":linear("T","U",b), "AB":linear("T","V",ab)}
        cells = [form("p","V",[[3,[]],["2/3",["y"]],[1,["u","v"]]]),
                 form("q","V",[[2,["x"]],[-1,["y","u"]]]),
                 times("w","p","q"), pull("a","A","w"), pull("ba","B","a"),
                 pull("direct","AB","w"), pull("ap","A","p"), pull("aq","A","q"),
                 times("product","ap","aq")]
        r = tested(notebook({"V":list("xyuv"),"U":list("ijk"),"T":list("st")}, cells, maps))
        self.assertEqual(r["ba"]["terms"], r["direct"]["terms"])
        self.assertEqual(r["product"]["terms"], r["a"]["terms"])

    def test_sage_example_and_rank_one(self):
        # Transpose of the column generator map in Sage's lift_morphism example.
        maps = {"A":linear("U","V",[[0,1,1],[1,1,2]]),
                "R":linear("U","V",[[1,-2,3],[2,-4,6]])}
        cells = [form("w","V",[[1,["x","y"]]]),pull("p","A","w"),pull("z","R","w")]
        r = tested(notebook({"V":list("xy"),"U":list("abc")}, cells, maps))
        self.assertEqual(r["p"]["terms"], [["-1",list("ab")],["-1",list("ac")],["1",list("bc")]])
        self.assertEqual(r["z"]["terms"], [])

    def test_reorder_zero_contributions_and_high_degrees(self):
        cells = [form("u","U",[[2,list("zx")],[1,list("xz")],[1,list("zzy")],
                               ["0/4",[]],[-3,[]]]),grade("high","u",12),
                 grade("scalar","u",0)]
        r = tested(notebook({"U":list("xyz")},cells))
        self.assertEqual(r["u"]["terms"], [["-3",[]],["-1",list("xz")]])
        self.assertEqual(r["scalar"]["terms"], [["-3",[]]])
        self.assertEqual(r["high"]["terms"], [])

    def test_bad_inputs(self):
        base = notebook({"V":["x"], "U":["u"]}, [form("a","V",[[1,["x"]]])],
                        {"A":linear("U","V",[[1]])})
        for coeff in ["1/0", True, 0.25, "rat"]:
            book = copy.deepcopy(base)
            book["cells"][0]["terms"][0][0] = coeff
            with self.assertRaises(ValueError):
                wedge.run(book)
        for cell in [grade("deg","a",-1), pull("p","A","q"), grade("a","a",0),
                     form("u","V",[[1,["z"]]]), times("mix","a","q")]:
            book = copy.deepcopy(base)
            book["cells"].extend([form("q","U",[]),cell])
            with self.assertRaises(ValueError):
                wedge.run(book)
        base["maps"]["A"]["matrix"] = [[1,0]]
        with self.assertRaisesRegex(ValueError, "1×1"):
            wedge.run(base)

    def test_cli_tampered_certificate(self):
        book = str(ROOT / "examples/surface.json")
        def cli(*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"run.py"),*args],
                                  capture_output=True, text=True)
        report = json.loads(cli("run",book,"--json").stdout)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "certificate.json"
            path.write_text(json.dumps(report))
            self.assertEqual(cli("verify",book,str(path)).returncode,0)
            report["cells"][2]["trace"][1]["inversions"] = 7
            path.write_text(json.dumps(report))
            result = cli("verify",book,str(path))
            self.assertEqual(result.returncode,2)
            self.assertIn("重放不一致",result.stderr)


if __name__ == "__main__":
    unittest.main()
