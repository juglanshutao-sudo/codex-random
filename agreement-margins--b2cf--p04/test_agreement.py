import itertools
import unittest

from agreement import analyse, measure, orbit_key, tables
from evidence.v0 import item_scores


def raw_tables(n):
    return [t for t in itertools.product(range(n+1), repeat=4) if sum(t) == n]


def brute_reversal(rows):
    for u, v in itertools.combinations(rows, 2):
        if u.kappa is not None and v.kappa is not None:
            if (u.kappa-v.kappa)*(u.ac1-v.ac1) < 0:
                return True
    return False


class Tests(unittest.TestCase):
    def test_item_oracle(self):
        labels = [(1,1),(1,0),(0,1),(0,0)]
        for n in range(1, 7):
            for cells in raw_tables(n):
                items = [pair for pair, count in zip(labels,cells) for _ in range(count)]
                row = measure(cells)
                self.assertEqual(item_scores(items), (row.kappa,row.ac1))

    def test_coverage_endpoints_and_reversal(self):
        for n in range(1, 9):
            raw = raw_tables(n)
            for a in range(n+1):
                for filters in ({}, {"r1":[0,n//2],"r2":[(n+1)//2,n]}, {"gap":0}):
                    rows = list(tables(n,a,**filters))
                    expected = [t for t in raw if t[0]+t[3] == a]
                    if "r1" in filters:
                        expected = [t for t in expected if t[0]+t[1] <= n//2
                                    and t[0]+t[2] >= (n+1)//2]
                    if "gap" in filters:
                        expected = [t for t in expected if t[1] == t[2]]
                    self.assertEqual(set(expected), {r.cells for r in rows})
                    if not filters:
                        self.assertEqual(len(rows), (a+1)*(n-a+1))
                    result = analyse(n,a,**filters)
                    self.assertEqual(result["reversal"] is not None, brute_reversal(rows))
                    if result["reversal"]:
                        u, v = result["reversal"]
                        self.assertIn(u["cells"], expected)
                        self.assertIn(v["cells"], expected)
                        self.assertLess(u["kappa"],v["kappa"])
                        self.assertGreater(u["ac1"],v["ac1"])
                    for field in ("kappa","ac1"):
                        b = result["bounds"][field]
                        lookup = {r.cells:getattr(r,field) for r in rows}
                        valid = [v for v in lookup.values() if v is not None]
                        self.assertEqual(b["undefined"], len(rows)-len(valid))
                        for key, select in [("min",min), ("max",max)]:
                            value = select(valid, default=None)
                            self.assertEqual(b[key],value)
                            self.assertEqual(set(b["at_"+key]),
                                             {k for k,v in lookup.items() if v is not None and v == value})

    def test_symmetry_and_class_ties(self):
        for n in range(1,8):
            for a in range(n+1):
                reps = {}
                for r in tables(n,a):
                    x,y,z,w = r.cells
                    for cells in [(x,z,y,w),(w,z,y,x),(w,y,z,x)]:
                        other = measure(cells)
                        self.assertEqual((other.kappa,other.ac1),(r.kappa,r.ac1))
                    reps[orbit_key(r.cells)] = r
                pairs = list(itertools.combinations([r for r in reps.values() if r.kappa is not None],2))
                ties = analyse(n,a)["ties_on_classes"]
                self.assertEqual(ties, dict(kappa=sum(u.kappa == v.kappa for u,v in pairs),
                                            ac1=sum(u.ac1 == v.ac1 for u,v in pairs),
                                            both=sum((u.kappa,u.ac1)==(v.kappa,v.ac1) for u,v in pairs)))

    def test_degenerate_and_empty(self):
        perfect = analyse(4,4)
        self.assertEqual(perfect["bounds"]["kappa"]["undefined"], 2)
        self.assertEqual(perfect["bounds"]["ac1"]["min"], 1)
        all_negative = measure((0,0,0,1)).record()
        self.assertIsNone(all_negative["positive_agreement"])
        self.assertEqual(all_negative["negative_agreement"],1)
        empty = analyse(3,3,[0,0],[3,3])
        self.assertEqual(empty["feasible"],0)
        self.assertEqual(empty["bounds"]["kappa"]["at_min"],[])
        for args in [(0,0), (3,4), (3,2,[1,0]), (3,2,None,None,-1)]:
            with self.assertRaises(ValueError):
                analyse(*args)
