"""Independent recurrence, exact single-draw ranking, and a displayed tie witness."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from math import comb, sqrt
import csv
import io
from pathlib import Path
import statistics
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frozen import cli, frozen, rows


def curve(counts, limit):
    absent = {c:F(1) for c in counts}
    multiplicity = Counter(counts)
    total = sum(counts)
    for m in range(limit+1):
        yield sum((1-p)*multiplicity[c] for c,p in absent.items())
        if m < limit:
            for c,p in absent.items():
                absent[c] *= F(total-c-m, total-m)


def width_distribution(counts, depth):
    # Coefficients of product (1 + y * ((1+x)^n - 1)).
    coeff = {(0,0):1}
    for n in counts:
        updated = defaultdict(int, coeff)
        for (drawn, richness), count in coeff.items():
            for i in range(1,min(depth-drawn,n)+1):
                updated[drawn+i, richness+1] += count * comb(n,i)
        coeff = updated
    scale = comb(sum(counts),depth)
    return {s:F(c,scale) for (m,s),c in coeff.items() if m == depth}


with frozen("P03") as src:
    comparisons = {(r["scenario"], int(r["depth"])):r for r in rows(src/"evidence/registered/curves.csv")}
    summary = {(r["scenario"],int(r["depth"])):r for r in rows(src/"evidence/registered/summary.csv")}
    draws = defaultdict(list)
    for r in rows(src/"evidence/registered/draws.csv"):
        draws[r["scenario"],int(r["depth"])].append(int(r["richness_a"])-int(r["richness_b"]))
    nc = 0
    for path in sorted((src/"data").glob("*.csv")):
        counts = defaultdict(list)
        for r in rows(path):
            counts[r["group"]].append(int(r["count"]))
        a,b = counts.values()
        mmax = min(sum(a),sum(b))
        for m, (ea,eb) in enumerate(zip(curve(a,mmax),curve(b,mmax),strict=True)):
            row = comparisons[path.stem,m]
            assert all(abs(float(row[k])-float(v)) < 5.01e-10 for k,v in
                       (("expected_a",ea),("expected_b",eb),("exact_delta",ea-eb)))
            nc += 1
            if (path.stem,m) in summary:
                s = summary[path.stem,m]
                d = draws[path.stem,m]
                assert len(d)==400 and int(s["draw_a_lt_b"]) == sum(v<0 for v in d)
                assert int(s["draw_equal"]) == d.count(0) and int(s["draw_a_gt_b"]) == sum(v>0 for v in d)
                assert abs(float(s["mc_se"])-statistics.stdev(d)/sqrt(len(d)))<5.01e-10
                assert abs(float(s["mc_delta"])-statistics.mean(d))<5.01e-10
        if path.stem=="r08":
            ca,cb = width_distribution(a,36),width_distribution(b,36)
            odds = Counter()
            for na, pa in ca.items():
                for nb, pb in cb.items():
                    odds[(na>nb)-(na<nb)] += pa*pb
            assert sum(odds.values()) == 1
            print("r08 depth=36 exact P(A<B), P(tie), P(A>B):", *[round(float(odds[k]),9) for k in (-1,0,1)])
    print("independent curve values checked:",nc,"summaries:",len(summary),"raw draws:",sum(map(len,draws.values())))
    witness = src.parent/"tiny.csv"
    witness.write_text("group,category,count\nA,c,50\nA,d,50\nB,c,49\nB,d,51\n")
    out = cli(src,"run.py","compare",witness,"--depth","51")
    assert out.returncode == 0
    exact = F(1,comb(100,51))
    assert list(curve([50,50],51))[-1]-list(curve([49,51],51))[-1] == exact
    print("two equal-total, two-category groups at m=51. True positive difference=",exact)
    print("CLI:",out.stdout.strip())
    experiment = cli(src,"run.py","experiment","--output",src.parent/"rerun")
    assert experiment.returncode == 0, experiment.stderr
    identical = []
    for p in sorted((src/"evidence/registered").glob("*")):
        assert p.read_bytes() == (src.parent/"rerun"/p.name).read_bytes()
        identical.append(p.name)
    print("fresh default run byte-identical:",", ".join(identical))
