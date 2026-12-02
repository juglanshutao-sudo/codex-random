import copy
import io
import json
import random
import tempfile
import unittest
from xml.etree import ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path

from job import load, parse
from kerf import main
from replay import inspect, verify
from solver import EXACT_PIECES, plan

HERE = Path(__file__).resolve().parent


def order(stock, parts, k):
    return {"kerf": k,
            "stock": [dict(id=f"S{i}", width=w, height=h, qty=q) for i, (w, h, q) in enumerate(stock)],
            "parts": [dict(id=f"P{i}", width=w, height=h, qty=q, rotate=r)
                      for i, (w, h, q, r) in enumerate(parts)]}


def solve(raw, method="exact", budget=150_000):
    job = parse(raw)
    result = plan(job, method, budget)
    if result["status"] == "feasible":
        result["inspection"] = inspect(job, result["trees"])
        verify(job, result)
    return result


def exhaustive_oracle(raw):
    """Populate each rectangle with all item masks obtainable by every integer cut.

    Uses labeled copies, trims with an empty occupied set anywhere, and no search
    routines, symmetry pruning, kerf-fit helper or bounds from the planner.
    """
    pieces = [p for p in raw["parts"] for _ in range(p["qty"])]
    k = raw["kerf"]

    @lru_cache(None)
    def masks(w, h):
        got = {0}
        if w == 0 or h == 0:
            return got
        for i, p in enumerate(pieces):
            if (w, h) == (p["width"], p["height"]) or (p["rotate"] and
                  (w, h) == (p["height"], p["width"])):
                got.add(1 << i)
        for vertical, span in ((True, w), (False, h)):
            for pos in range(0 if k else 1, span-k+1 if k else span):
                remain = span - pos - k
                if max(pos, remain) == 0:
                    continue
                a = masks(pos, h) if vertical else masks(w, pos)
                b = masks(remain, h) if vertical else masks(w, remain)
                got.update(i | j for i in a for j in b if not i & j)
        return got

    total = {0}
    for sheet in raw["stock"]:
        for _ in range(sheet["qty"]):
            m = masks(sheet["width"], sheet["height"])
            total = {i | j for i in total for j in m if not i & j}
    return (1 << len(pieces)) - 1 in total


class PlannerTests(unittest.TestCase):
    def test_kerf_pair(self):
        raw = order([(100,50,1)], [(49,50,2,False)], 2)
        cert = solve(raw)
        self.assertEqual(cert["trees"][0]["at"], 49)
        self.assertEqual(cert["inspection"]["area_mm2"]["kerf"], 100)
        raw["parts"][0]["width"] = 50
        self.assertEqual(solve(raw)["reason"], "exact_space_exhausted")

    def test_trim_edges(self):
        for k, width, outcome in [(2, 11, "infeasible"), (2,12,"feasible"),
                                  (2,13,"feasible"), (0,11,"feasible"), (16,10,"feasible")]:
            with self.subTest(k=k, width=width):
                r=solve(order([(width,9,1)],[(10,9,1,False)],k))
                self.assertEqual(r["status"], outcome)
                if k == 2 and width == 12:
                    self.assertEqual(r["inspection"]["leaves"][-1]["rect"], [12,0,0,9])

    def test_rotation_lock_and_identities(self):
        raw=order([(6,2,3)],[(2,6,1,True),(2,6,2,True)],1)
        result=solve(raw)
        self.assertEqual(result["inspection"]["counts"], {"P0":1,"P1":2})
        self.assertTrue(all(l["rotated"] for l in result["inspection"]["leaves"]))
        raw["parts"][0]["rotate"] = False
        self.assertEqual(solve(raw)["status"], "infeasible")

    def test_multisheet_allocation_skips_stock(self):
        r=solve(order([(1,1,2),(5,3,1),(3,9,1)],[(3,9,1,False),(5,3,1,False)],2))
        self.assertEqual(r["inspection"]["area_mm2"]["unopened"], 2)
        self.assertEqual([r["trees"][i]["kind"] for i in (0,1)], ["offcut","offcut"])

    def test_non_greedy_and_bounded_search(self):
        raw=order([(8,5,1)],[(4,2,2,False),(5,2,1,False)],0)
        self.assertEqual(solve(raw,"auto")["reason"], "exact_witness")
        self.assertEqual(solve(raw,"auto",0)["status"], "unknown")
        self.assertEqual(solve(raw,"exact",0)["exact_work"], 0)
        self.assertEqual(solve(raw),solve(raw))
        large=order([(13,1,1)],[(1,1,EXACT_PIECES+1,False)],0)
        self.assertEqual(solve(large)["reason"], "exact_piece_limit")
        self.assertEqual(solve(large,"auto")["status"], "feasible")

    def test_replay_tamper(self):
        raw=load(HERE/"demo/cabinet.json")
        cert=solve(raw,"auto")
        for edit in ("at","size","quantity","rotation","summary","sequence","order","bool","fields"):
            with self.subTest(edit=edit):
                bad=copy.deepcopy(cert)
                root=bad["trees"][0]
                if edit=="at": root["at"]+=1
                if edit=="size": root["size"][1]-=1
                if edit=="quantity":
                    leaf = root
                    while leaf["kind"]=="cut": leaf=leaf["a"]
                    leaf["id"]="隔板"
                if edit=="rotation":
                    leaf=root
                    while leaf["kind"]=="cut": leaf=leaf["a"]
                    leaf["rotated"]=True
                if edit=="summary": bad["inspection"]["area_mm2"]["kerf"]=0
                if edit=="sequence": bad["inspection"]["cuts"].reverse()
                if edit=="order": bad["order_sha256"]="0"*64
                if edit=="bool": root["at"]=True
                if edit=="fields": root["A"]=root["a"]
                with self.assertRaises(ValueError): verify(parse(raw),bad)

    def test_narrow_labels_in_exported_svg(self):
        raw = load(HERE / "demo/strip-rack.json")
        with tempfile.TemporaryDirectory() as temp:
            for vertical in (True, False):
                if not vertical:
                    for row in raw["stock"] + raw["parts"]:
                        row["width"], row["height"] = row["height"], row["width"]
                folder = Path(temp)
                case, cert, html = [folder / f for f in ("order", "cert", "sheet.html")]
                case.write_text(json.dumps(raw))
                self.assertEqual(main(["plan", str(case), "-o", str(cert)]), 0)
                self.assertEqual(main(["print", str(case), str(cert), "-o", str(html)]), 0)
                svg = html.read_text().partition("<svg")[2].partition("</svg>")[0]
                root = ET.fromstring("<svg" + svg + "</svg>")
                labels = [t.text for t in root.findall("{*}text")]
                self.assertEqual(labels, [str(i) for i in range(1, 21)])
                self.assertEqual(len(root.findall("{*}rect")), 39)

    def test_subpixel_piece_has_printable_locator(self):
        from sheetprint import render
        raw = order([(1_000_000, 1_000_000, 1)], [(1, 1, 1, False)], 2)
        job = parse(raw)
        result = solve(raw, "auto")
        html = render(job, result["inspection"])
        self.assertIn('class="locator"', html)
        self.assertIn('图号 1 · P0', html)
        self.assertIn("左上 (0, 0) mm · 1 × 1 mm", html)

    def test_input_contract(self):
        raw=order([(5,5,1)],[(1,1,1,False)],0)
        for tab, field, value in [("parts","qty",True),("parts","rotate",1),("stock","qty",0),
                          ("stock","width",1.5),("parts","id","\n"),("parts","height",10**9)]:
            with self.subTest(field=field):
                bad=copy.deepcopy(raw)
                bad[tab][0][field]=value
                with self.assertRaises(ValueError): parse(bad)
        raw["parts"].append(raw["parts"][0].copy())
        with self.assertRaisesRegex(ValueError,"duplicate"): parse(raw)

    def test_every_small_pair_against_all_integer_cuts(self):
        # 4 stock sizes × 3 kerfs × 21 unordered pairs = 252 decisions.
        shapes = [(1,1,False),(1,2,False),(2,1,True),(2,2,False),(1,3,True),(3,2,False)]
        for w,h in ((2,2),(3,3),(3,4),(5,3)):
            for k in (0,1,2):
                for a,b in combinations_with_replacement(shapes,2):
                    raw=order([(w,h,1)],[(a[0],a[1],1,a[2]),(b[0],b[1],1,b[2])],k)
                    expected=exhaustive_oracle(raw)
                    self.assertEqual(solve(raw)["status"], "feasible" if expected else "infeasible",raw)

    def test_seeded_multisheet_oracle(self):
        rng=random.Random(77613)
        for _ in range(300):
            stock=[(rng.randint(2,6),rng.randint(2,6),1) for _ in range(rng.randint(1,2))]
            pieces=[(rng.randint(1,4),rng.randint(1,4),1,bool(rng.getrandbits(1)))
                    for _ in range(rng.randint(1,4))]
            raw=order(stock,pieces,rng.randint(0,2))
            self.assertEqual(solve(raw)["status"],
                             "feasible" if exhaustive_oracle(raw) else "infeasible",raw)

    def test_cli_saved_certificate_print_and_failure(self):
        raw=order([(9,5,1)],[(3,5,1,False)],1)
        raw["parts"][0]["id"]="<B>&"
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            case,cert,html=(Path(d)/name for name in ("case.json","plan.json","print.html"))
            case.write_text(json.dumps(raw))
            self.assertEqual(main(["plan",str(case),"-o",str(cert)]),0)
            self.assertEqual(main(["verify",str(case),str(cert)]),0)
            self.assertEqual(main(["print",str(case),str(cert),"-o",str(html)]),0)
            self.assertIn("&lt;B&gt;&amp;",html.read_text())
            self.assertIn("切割顺序",html.read_text())
            self.assertEqual(main(["plan",str(case),"-o",str(case)]),2)
            bad=json.loads(cert.read_text())
            bad["inspection"]["cuts"].clear()
            cert.write_text(json.dumps(bad))
            self.assertEqual(main(["verify",str(case),str(cert)]),2)
            self.assertEqual(main(["print",str(case),str(cert),"-o",str(cert)]),2)
            self.assertEqual(main(["plan",str(HERE/"demo/impossible.json")]),3)
            self.assertEqual(main(["plan",str(case),"--strategy","exact","--budget","0"]),4)
            case.write_text('{"stock":[],"stock":[]}')
            self.assertEqual(main(["plan",str(case)]),2)


if __name__ == "__main__":
    unittest.main()
