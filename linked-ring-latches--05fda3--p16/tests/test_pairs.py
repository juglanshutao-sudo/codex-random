import copy
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from solve import Board,load,search
from check import verify
from projections import tables
from test_rings import brute

class PairBounds(unittest.TestCase):
    def test原证书与新证书可独立携带(self):
        raw=load(ROOT/"examples/three.json")
        for name in ("three","three-pairs"):
            verify(raw,load(ROOT/f"demo/{name}.json"))
        good=search(Board.parse(raw),1000,"pairs")
        self.assertEqual(good,load(ROOT/"demo/three-pairs.json"))
        self.assertEqual((good["rank_start_bound"],good["start_bound"],good["distance"]),(7,10,13))
        wrong=copy.deepcopy(good); wrong["lower_cut"].pop("001:001:001")
        with self.assertRaises(ValueError): verify(raw,wrong)
        wrong=copy.deepcopy(good); wrong["pair_rows"]=[[0,2],[0,2]]
        with self.assertRaises(ValueError): verify(raw,wrong)

    def test每个可达态投影下界可采纳且相邻一致(self):
        raw=load(ROOT/"examples/three.json"); b=Board.parse(raw)
        db=tables(b,8192)
        for state in product(range(8),repeat=3):
            start=b.label(state).split(":")
            d=brute({**raw,"start":start})
            if d is None:
                continue
            def h(s):
                return max(table[s[i],s[j]] for (i,j),table in db)
            self.assertLessEqual(h(state),d)
            for _,n in b.neighbors(state): self.assertLessEqual(abs(h(state)-h(n)),1)

    def test抽象负例与全排奇偶负例(self):
        for name in ("sealed","parity"):
            raw=load(ROOT/f"examples/{name}.json")
            good=search(Board.parse(raw),1000,"pairs")
            self.assertEqual(good["status"],"unreachable")
            verify(raw,good)
            if name=="sealed":
                self.assertEqual(good["expanded"],0)
                wrong=copy.deepcopy(good); wrong["goal_closure"].remove("000:001")
                with self.assertRaises(ValueError): verify(raw,wrong)
            else:
                self.assertNotIn("goal_closure",good); self.assertEqual(len(good["closure"]),4)
                self.assertEqual(good["abstract_expanded"],12)

    def test预算不把残库当不可达(self):
        s=load(ROOT/"examples/three.json"); b=Board.parse(s)
        for cap in (0,20,63):
            result=search(b,0,"pairs",cap)
            self.assertEqual((result["status"],result["abstract_expanded"],result["start_bound"]),("budget",0,7))
        one=search(b,1000,"pairs",64)
        self.assertEqual(len(one["pair_rows"]),1)
        self.assertEqual(one["abstract_expanded"],32)
        verify(s,one)
        sealed=Board.parse(load(ROOT/"examples/sealed.json"))
        self.assertEqual(search(sealed,0,"pairs",64,total_limit=0)["status"],"budget")
        result=search(sealed,0,"pairs",64,total_limit=64)
        self.assertEqual((result["status"],result["expanded"]),("unreachable",0))
        with self.assertRaises(ValueError): search(b,1,"pairs",-1)
