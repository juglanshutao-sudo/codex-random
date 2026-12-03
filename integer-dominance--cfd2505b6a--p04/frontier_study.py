"""导出前沿研究原始点，并用完整可行集与直线交点核验策略见证及权重区间。"""
import argparse
import random
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path

from frontier import CASES_V3, analyse
from ledger import Pool
from study import write_csv, write_json

SCENARIOS = [
    ("bend", Pool(*CASES_V3["bend"]), "AB", "skip", Q(7,24)),
    ("bend_half", Pool(*CASES_V3["bend"],split=2), "AB", "skip", Q(7,24)),
    ("rect", Pool(*CASES_V3["rect"]), "AB", "skip", Q(1,2)),
    ("coarse_half", Pool(*CASES_V3["coarse"],split=2), "AB", "skip", Q(1,2)),
    ("both_now", Pool(*CASES_V3["tradeoff"]), "AB", "skip", Q(1,2)),
    ("b_late", Pool(*CASES_V3["late"]), "AB", "skip", Q(1,2)),
    ("blocked_stop", Pool((6,6),(1,1),(1,2)), "AB", "stop", Q(1,3)),
    ("blocked_skip", Pool((6,6),(1,1),(1,2)), "AB", "skip", Q(1,3)),
    ("exclusive", Pool(*CASES_V3["tiebreak"]), "AB", "skip", Q(1,2)),
    ("exclusive_ba", Pool(*CASES_V3["tiebreak"]), "BA", "skip", Q(1,2))
]


def enumerate_points(pool):
    h,k = pool.capacity
    a,b = pool.a,pool.b
    split = pool.split
    def max_count(spec):
        return min(c*split//x for c,x in zip((h,k),spec) if x)
    points = {}
    for i,j in product(range(max_count(a)+1),range(max_count(b)+1)):
        cpu = Q(a[0]*i + b[0]*j,split)
        mem = Q(a[1]*i + b[1]*j,split)
        if cpu > h or mem > k:
            continue
        sa = max(Q(i*a[0],h*split),Q(i*a[1],k*split))
        sb = max(Q(j*b[0],h*split),Q(j*b[1],k*split))
        points[i,j] = dict(n_a=i, n_b=j, share_a=sa, share_b=sb, minimum=min(sa,sb),
                           work=Q(i+j,split), cpu_left=h-cpu, memory_left=k-mem)
    return points


def verify_intervals(rows):
    # 独立构造所有两条目标直线的交点，再在每一个开区间内取中点。
    max_f = max(r["minimum"] for r in rows)
    max_w = max(r["work"] for r in rows)
    lines = []
    cuts = {Q(0),Q(1)}
    for row in rows:
        f = row["minimum"]/max_f if max_f else Q(0)
        w = row["work"]/max_w
        lines.append((w,f-w))
    for (b,m),(c,n) in combinations(lines,2):
        if m != n:
            x = (c-b)/(m-n)
            if 0 < x < 1:
                cuts.add(x)
    for r in rows:
        interval = r["fair_weight_interval"]
        if interval is not None:
            assert set(interval) <= cuts
    ordered = sorted(cuts)
    probes = cuts | {(a+b)/2 for a,b in zip(ordered,ordered[1:])}
    for x in probes:
        values = [w + m*x for w,m in lines]
        for row,v in zip(rows,values):
            interval = row["fair_weight_interval"]
            contains = interval is not None and interval[0] <= x <= interval[1]
            assert contains == (v == max(values))


def verify(pool, report, raw):
    expected_prefix = [0,0]
    if pool.arrival[0] != pool.arrival[1]:
        early = int(pool.arrival[1] < pool.arrival[0])
        head_start = abs(pool.arrival[0] - pool.arrival[1])
        solo_capacity = max(n[early] for n in raw if n[1-early] == 0)
        expected_prefix[early] = min(head_start,solo_capacity)
    for policy in report["policies"].values():
        assert policy["prefix"] == tuple(expected_prefix)
        if not any(expected_prefix):
            assert policy["prefix_witness"] == policy["offline_witness"]
    for branch in report["boundaries"]:
        prefix = branch["prefix"]
        allowed = {n:(r["minimum"],r["work"]) for n,r in raw.items()
                   if all(i>=j for i,j in zip(n,prefix))}
        objectives = set(allowed.values())
        best = {o for o in objectives if not any(q[0]>=o[0] and q[1]>=o[1] and q!=o for q in objectives)}
        listed = {n:(r["minimum"],r["work"]) for r in branch["rows"] for n in r["allocations"]}
        assert listed == {n:o for n,o in allowed.items() if o in best}
        verify_intervals(branch["rows"])
        feasible_work = [w for f,w in objectives if f >= report["floor"]]
        chosen = branch["at_floor"]
        assert (chosen["work"] if chosen else None) == max(feasible_work,default=None)
        for policy in report["policies"].values():
            if prefix != (0,0) and prefix != policy["prefix"]:
                continue
            if prefix == (0,0):
                hint = policy["offline_witness"]
            else:
                hint = policy["prefix_witness"]
            point = allowed[policy["counts"]]
            assert point == (policy["minimum"],policy["work"])
            if hint is None:
                assert point in best
            else:
                better = allowed[hint["counts"]]
                assert better in best and better != point
                assert better[0] - point[0] == hint["minimum_gain"] >= 0
                assert better[1] - point[1] == hint["work_gain"] >= 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence/v3"))
    out = parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    table, cases = [], {}
    for name,pool,tie,mode,floor in SCENARIOS:
        raw = enumerate_points(pool)
        report = analyse(pool,tie,mode,floor)
        verify(pool, report, raw)
        cases[name] = report
        table.extend({"scenario":name,**row} for row in raw.values())
    # 研究结论逐项锁定，包含一个所有线性偏好都错过的非支配点。
    assert [r["fair_weight_interval"] for r in cases["bend"]["boundaries"][0]["rows"]] == [
        [0,Q(1,4)],None,[Q(1,4),1]]
    cpu = cases["coarse_half"]["policies"]["cpu"]["offline_witness"]
    assert cpu == {"counts":(3,4),"minimum_gain":Q(5,13),"work_gain":Q(1,2)}
    assert cases["b_late"]["boundaries"][1]["prefix"] == (2,0)
    assert cases["b_late"]["boundaries"][1]["at_floor"] is None
    assert cases["rect"]["boundaries"][0]["rows"][0]["allocations"] == [(3,3),(4,2)]
    rng = random.Random(619)
    for _ in range(120):
        c = rng.randint(3,9),rng.randint(3,9)
        jobs = []
        for _ in range(2):
            v = rng.randint(0,c[0]),rng.randint(0,c[1])
            jobs.append(v if any(v) else (1,0))
        p = Pool(c,*jobs,(rng.randint(0,4),rng.randint(0,4)),rng.randint(1,3))
        verify(p, analyse(p,rng.choice(["AB","BA"]),rng.choice(["skip","stop"]),Q(rng.randint(0,6),6)),
               enumerate_points(p))
    write_json(out / "frontiers.json",cases)
    write_csv(out / "attainable.csv",table)
    print(f"{len(cases)} 组命名案例，{len(table)} 个逐点记录，另核验固定种子 619 的 120 个小池。")


if __name__ == "__main__":
    main()
