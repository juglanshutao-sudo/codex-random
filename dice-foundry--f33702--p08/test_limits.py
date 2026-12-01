"""Adverse stock and persistence checks; positional permutation oracle is independent."""
from itertools import permutations,combinations_with_replacement
import json
from pathlib import Path
import tempfile
import unittest
from foundry import solve
from test_packet import HERE,cli


class Limits(unittest.TestCase):
    def test_two_face_triples_against_unpruned_permutations(self):
        # 28 multisets of six labels, two rules, cycle and chain.
        for stock in combinations_with_replacement((-1,0,2),6):
            assignments=set(permutations(stock))
            for rule in ("majority","reroll"):
                for edges in ([(0,1),(1,2),(2,0)],[(0,2),(2,1)]):
                    def qualifies(p):
                        for a,b in edges:
                            comps = [(x>y)-(x<y) for x in p[2*a:2*a+2] for y in p[2*b:2*b+2]]
                            if (comps.count(1)<=2 if rule=="majority" else sum(comps)<=0):
                                return False
                        return True
                    expected=any(qualifies(p) for p in assignments)
                    spec={"sizes":{"A":2,"B":2,"C":2},"inventory":list(stock),"rule":rule,
                          "edges":[["ABC"[i],"ABC"[j]] for i,j in edges]}
                    result=solve(spec,10000)
                    self.assertEqual(result["status"],"solved" if expected else "exhausted",(spec,result))

    def test_budget_stops_only_if_another_candidate_exists(self):
        spec=json.loads((HERE/"examples/no-cycle.json").read_text())
        self.assertEqual(solve(spec,13)["status"],"exhausted")
        self.assertEqual(solve(spec,12)["status"],"budget")

    def test_reject_stock_corruption_without_publishing_kit(self):
        design=json.loads((HERE/"proof/table-kit/design.json").read_text())
        design["faces"]["Moss"][1]=-10
        with tempfile.TemporaryDirectory() as t:
            p,q=Path(t)/"bad.json",Path(t)/"output"
            p.write_text(json.dumps(design))
            result=cli("open",p,q)
            self.assertEqual(result.returncode,2)
            self.assertIn("inventory",result.stderr)
            self.assertFalse(q.exists())

    def test_missed_edges_reopen_and_expose_exact_counts(self):
        ds={"A":[1,1],"B":[2,2,1]}
        spec={"inventory":[1,1,1,2,2],"sizes":{"A":2,"B":3},"rule":"reroll","edges":[["A","B"]]}
        with tempfile.TemporaryDirectory() as tmp:
            p,q=Path(tmp)/"in.json",Path(tmp)/"check"
            p.write_text(json.dumps({"format":"dice-foundry/1","faces":ds,"spec":spec}))
            self.assertEqual(cli("open",p,q).returncode,5)
            result=json.loads((q/"audit.json").read_text())
            ab=next(r for r in result["matrix"] if (r["left"],r["right"])==("A","B"))
            self.assertEqual((ab["wins"],ab["ties"],ab["losses"],ab["decisive_win"]),(0,2,4,"0"))
            self.assertFalse(result["target_met"])

    def test_die_ids_can_match_inventory_column_names(self):
        import csv
        spec={"sizes":{"label":2,"available":2},"inventory":[1,1,3,3],
              "edges":[["available","label"]],"rule":"majority"}
        with tempfile.TemporaryDirectory() as t:
            p,q=Path(t)/"spec.json",Path(t)/"kit"
            p.write_text(json.dumps(spec))
            self.assertEqual(cli("solve",p,q).returncode,0)
            with (q/"inventory.csv").open() as stream:
                for row in csv.DictReader(stream):
                    self.assertEqual(set(row),{"label","available","allocated","die/label","die/available"})
                    self.assertEqual(int(row["available"]),int(row["die/label"])+int(row["die/available"]))
