"""Check the study ledgers against independent integer step recurrences."""
import csv
import json
import math
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

from compass import matched

ROOT = Path(__file__).resolve().parent
UNIFORM = (F(1,4),)*4


@lru_cache(maxsize=128)
def walk_laws(n, probs):
    den = math.lcm(*(p.denominator for p in probs))
    weights = [int(p*den) for p in probs]
    states = {(0,0): 1}
    for _ in range(n):
        nxt = Counter()
        for (x,y), mass in states.items():
            for (dx,dy), w in zip(((1,0),(0,1),(-1,0),(0,-1)), weights):
                if w:
                    nxt[x+dx,y+dy] += w*mass
        states = nxt
    direction = Counter()
    for (x,y), mass in states.items():
        direction[x*x+y*y] += mass
    axis = Counter()
    horizontal = probs[0]+probs[2]
    for k in range(n+1):
        axis[abs(2*k-n)] += math.comb(n,k)*horizontal**k*(1-horizontal)**(n-k)
    return {k:F(m,den**n) for k,m in direction.items()}, axis


def load(name):
    with (ROOT/"evidence"/name).open() as rows:
        return list(csv.DictReader(rows))


def check():
    cells = {}
    for row in load("grid.csv"):
        key = tuple(row[k] for k in ("n","alpha","h","q"))
        for s in ("D","A"):
            cells[key + (s,)] = row
    n_matched = 0
    for row in load("v3-matched.csv"):
        key = tuple(row[k] for k in ("n","alpha","h","q","statistic"))
        original = cells.pop(key)
        n, alpha, i = int(row["n"]), F(row["alpha"]), ("D","A").index(row["statistic"])
        probs = tuple(F(row[k]) for k in ("E","N","W","S"))
        null, alt = walk_laws(n,UNIFORM)[i], walk_laws(n,probs)[i]
        s, mix = int(row["boundary"]), F(row["conditional_reject"])
        assert 0 <= mix < 1 and null[s] == F(row["null_boundary_mass"])
        assert alt.get(s,0) == F(row["alternative_boundary_mass"])
        for target, law in (("size",null),("power",alt)):
            hard = sum(m for t,m in law.items() if t>s)
            assert hard == F(row["nonrandom_"+target]) == F(original[row["statistic"]+"_"+target])
            soft = hard + mix * law.get(s,0)
            assert soft == F(row["matched_"+target])
            if target == "size":
                assert soft == alpha
        n_matched += 1
    assert not cells and n_matched == 450
    probes = load("v2-boundary.csv")
    for row in probes:
        n, alpha = int(row["n"]), F(row["alpha"])
        i = ("D","A").index(row["statistic"])
        null = walk_laws(n,UNIFORM)[i]
        alt = walk_laws(n,(F(3,4),F(1,8),0,F(1,8)))[i]
        accepted = {s for s in null if sum(m for k,m in null.items() if k>=s) <= alpha}
        assert (str(min(accepted)) if accepted else "") == row["critical_ge"]
        assert sum(null[s] for s in accepted) == F(row["actual_size"])
        assert sum(alt.get(s,0) for s in accepted) == F(row["power"])
        if F(row["delta"]) == 0:
            stats = matched(n,alpha,UNIFORM)[i]
            assert stats["matched_size"] == alpha and stats["conditional_reject"] == 0
    for alpha in (F(1,10**9), F(999999999,10**9)):
        for result in matched(1,alpha,(F(1),0,0,0)):
            assert result["matched_power"] == result["matched_size"] == alpha
    return {"equal_size_grid_rows": n_matched, "attainable_boundary_probes":len(probes),
            "exact_attainable_levels_with_zero_randomization":4,"single_score_edge_levels":2,
            "direction_oracle":"integer planar step convolution",
            "axis_oracle":"binomial horizontal count","comparisons":"exact rational"}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
