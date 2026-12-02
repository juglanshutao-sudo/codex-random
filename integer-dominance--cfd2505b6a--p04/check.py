"""直接穷举与连续多边形顶点作独立核验，不复用求解器的份额与容量函数。"""
import csv
import json
from pathlib import Path
import random
import unittest
from fractions import Fraction as Q
from itertools import combinations, product

from ledger import CASES, Pool, dispatch, fluid, lattice, run


def reference(pool):
    h, k = pool.capacity
    demand = [tuple(Q(v, pool.split) for v in job) for job in (pool.a, pool.b)]
    (ax, ay), (bx, by) = demand
    wa, wb = [max(x/h, y/k) for x, y in demand]

    def feasible(i, j):
        return i >= 0 and j >= 0 and i * ax + j * bx <= h and i * ay + j * by <= k

    def score(p):
        return tuple(sorted((p[0]*wa, p[1]*wb)))

    def bound(v):
        return min(int(cap / x) for cap, x in zip((h,k), v) if x)

    points = [p for p in product(range(bound(demand[0])+1), range(bound(demand[1])+1)) if feasible(*p)]
    best = max(map(score, points))
    count = max(map(sum, points))
    fair = {p for p in points if score(p) == best}
    volume = {p for p in points if sum(p) == count}
    # 直接两两判断不支配，独立于逐列上界和排序扫描的实现。
    objectives = {p:(score(p), sum(p)) for p in points}
    def dominates(lhs, rhs):
        return lhs[0] >= rhs[0] and lhs[1] >= rhs[1] and lhs != rhs
    frontier = {p for p, obj in objectives.items() if not any(dominates(o, obj) for o in objectives.values())}

    # 两资源边界、两非负轴、两份额相等线构成分片线性目标的候选顶点。
    lines = [(ax,bx,h),(ay,by,k),(1,0,0),(0,1,0),(wa,-wb,0)]
    corners = []
    for (a,b,c),(d,e,f) in combinations(lines, 2):
        det = a*e - b*d
        if det:
            i, j = Q(c*e-b*f, det), Q(a*f-c*d, det)
            if feasible(i,j):
                corners.append((i,j))
    return len(points), fair, volume, frontier, max(map(score,corners))


class Verification(unittest.TestCase):
    def test_independent_models(self):
        rng = random.Random(70)
        pools = [Pool(*s) for s in CASES.values()]
        for _ in range(160):
            c = (rng.randrange(2, 10), rng.randrange(2, 10))
            jobs = []
            for i in range(2):
                v = (rng.randrange(c[0]+1), rng.randrange(c[1]+1))
                jobs.append(v if any(v) else (0,1))
            pools.append(Pool(c,*jobs,(rng.randrange(5), rng.randrange(5)),rng.choice([1,2])))
        for p in pools:
            with self.subTest(p=p):
                total, fair, volume, frontier, cont = reference(p)
                ref = lattice(p)
                self.assertEqual((ref["feasible"],set(ref["fair"]),set(ref["volume"]),set(ref["frontier"])),
                                 (total, fair, volume, frontier))
                n = fluid(p)
                self.assertTrue(min(p.remaining(n)) >= 0)
                self.assertEqual(tuple(p.describe(n)["sorted"]), cont)

    def test_trace_replay_and_name_swap(self):
        for settings in CASES.values():
            p=Pool(*settings)
            mirror=Pool(p.capacity,p.b,p.a,p.arrival[::-1])
            for policy in ("dominant","count","cpu"):
                count, steps = dispatch(p,policy)
                mirrored, _ = dispatch(mirror,policy,"BA")
                self.assertEqual(count, mirrored[::-1])
                ns = [0,0]
                before = -1
                for step in steps:
                    who = "AB".index(step["award"])
                    self.assertGreater(step["tick"], before)
                    self.assertGreaterEqual(step["tick"], p.arrival[who])
                    self.assertIn(step["award"], step["eligible"])
                    ns[who] += 1
                    self.assertEqual(ns,step["counts"])
                    self.assertEqual(tuple(p.remaining(ns)),tuple(step["remaining"]))
                    self.assertTrue(all(v>=0 for v in step["remaining"]))
                    before = step["tick"]
                self.assertEqual(tuple(ns),count)
                for job in (p.a,p.b):
                    self.assertTrue(any(x>r for x,r in zip(job,p.remaining(ns))))

    def test_named_counterfactuals(self):
        trade=run(Pool(*CASES["tradeoff"]))
        rows=trade["policies"]
        self.assertEqual((rows["fair"]["counts"], rows["fluid"]["remaining"], rows["volume"]["equiv"]),
                         ([1,6],[0,5],12))
        self.assertEqual(trade["frontier"],[(0,12),(1,6)])
        late=run(Pool(*CASES["late"]))
        self.assertEqual(late["policies"]["dominant"]["counts"],[2,0])
        for k in (1,2,4,8,24):
            p = Pool(*CASES["tradeoff"],split=k)
            self.assertEqual(p.describe(dispatch(p)[0])["equiv"],7)
            self.assertEqual(p.describe(fluid(p))["equiv"],7)
        p = Pool((8,10),(4,1),(0,3))
        self.assertEqual(fluid(p),(Q(5,3),Q(25,9)))  # 两者都耗内存，先触及内存上限。
        self.assertEqual(dispatch(Pool((4,4),(4,4),(4,4),(20,23)))[1][0]["tick"],20)

    def test_all_grid_rows(self):
        directory = Path(__file__).parent / "evidence/v1"
        totals = dict.fromkeys(json.loads((directory / "grid-summary.json").read_text()), 0)
        encountered = set()
        with (directory / "grid.csv").open() as handle:
            for row in csv.DictReader(handle):
                ax,ay,bx,by = (int(row[k]) for k in ("a_cpu","a_memory","b_cpu","b_memory"))
                encountered.add((ax,ay,bx,by))
                pts = [(i,j) for i,j in product(range(9),repeat=2)
                       if ax*i+bx*j<=8 and ay*i+by*j<=8]
                weights = (max(ax,ay),max(bx,by))
                def score(n):
                    return tuple(sorted(v*w for v,w in zip(n,weights)))
                def replay(order):
                    p = (0,0)
                    while True:
                        nxt = [(p[0]+1,p[1]),(p[0],p[1]+1)]
                        avail = [i for i in order if nxt[i] in pts]
                        if not avail:
                            return p
                        p = nxt[min(avail,key=lambda i:p[i]*weights[i])]
                ab, ba = replay([0,1]), replay([1,0])
                self.assertEqual(ab,(int(row["ab_a"]),int(row["ab_b"])))
                self.assertEqual(ba,(int(row["ba_a"]),int(row["ba_b"])))
                self.assertEqual(len(pts),int(row["feasible"]))
                best = max(map(score,pts))
                opt = [p for p in pts if score(p)==best]
                self.assertEqual(len(opt),int(row["fair_ties"]))
                self.assertIn((int(row["fair_a"]),int(row["fair_b"])),opt)
                observed = score(ab)
                self.assertEqual(Q(best[0]-observed[0],8),Q(row["min_share_gap"]))
                if best[0]==observed[0]:
                    self.assertEqual(Q(best[1]-observed[1],8),Q(row["second_gap_at_equal_min"]))
                max_jobs = max(map(sum,pts))
                self.assertEqual(max_jobs,int(row["max_jobs"]))
                totals["cases"] += 1
                totals["min_below_optimum"] += observed[0] < best[0]
                totals["second_below_at_equal_min"] += observed[0]==best[0] and observed[1]<best[1]
                totals["tie_changes_allocation"] += ab != ba
                totals["tie_changes_score"] += observed != score(ba)
                totals["integer_can_admit_both"] += best[0]>0
                totals["greedy_below_max_jobs"] += sum(ab)<max_jobs
        self.assertEqual(len(encountered),8**4)
        self.assertEqual(totals,json.loads((directory / "grid-summary.json").read_text()))

    def test_rejected_inputs(self):
        samples = [((0,5),(1,1),(1,1),(0,0),1), ((4,5),(0,0),(1,0),(0,0),1),
                   ((4,5),(5,2),(1,1),(0,0),1), ((4,5),(1,0),(1,1),(-1,0),1),
                   ((4,5),(1,0),(1,1),(0,0),0), ((1000,1000),(1,1),(1,1),(0,0),1)]
        for inp in samples:
            with self.subTest(inp=inp), self.assertRaises(ValueError):
                Pool(*inp)


if __name__ == "__main__":
    unittest.main(verbosity=2)
