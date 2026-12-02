"""Cross-check computations using an individual-set oracle and combinatorial results."""
import csv
import json
import sys
from fractions import Fraction as F
from math import comb
from pathlib import Path
from census import Design, estimates, hg_counts, interval, overlap, rows_and_summary
from designs import DESIGNS, balanced, favor_a, favor_b
from pilot import enumerate_pairs


def grid():
    minimum = (F(1), None)
    checked = 0
    for N in range(1, 13):
        for a in range(N+1):
            for b in range(N+1):
                law = overlap(Design(N, N//2, a, b, balanced, balanced))
                expected = {r: F(w, comb(N,b)) for r,w in hg_counts(N,a,b).items()}
                assert law == expected
                bias = sum(p*(estimates(a,b,r)[1]-N) for r,p in law.items())
                assert bias == -(N-a-b)*law.get(0, 0)
                coverage = F(0)
                for r,p in law.items():
                    low, high = interval(a,b,r)
                    inside = low <= N and (high is None or N <= high)
                    assert inside == (sum(x for k,x in law.items() if k<=r) >= F(1,40)
                                      and sum(x for k,x in law.items() if k>=r) >= F(1,40))
                    coverage += p*inside
                assert coverage >= F(95,100)
                if coverage < minimum[0]:
                    minimum = coverage, (N,a,b)
                checked += 1
    return {"designs":checked, "min_coverage":str(minimum[0]), "at_N_a_b":minimum[1]}


def named_set_checks():
    checked = 0
    for N in range(1,8):
        for a in range(N+1):
            for b in range(N+1):
                for rate2, odds2 in ((favor_a,F(9)), (balanced,F(1)), (favor_b,F(1,9))):
                    raw = enumerate_pairs(N,N//2,a,b,F(9),odds2)
                    law = overlap(Design(N,N//2,a,b,favor_a,rate2))
                    assert law == {r:F(w,sum(raw.values())) for r,w in raw.items()}
                    checked += 1
    return checked


def registered():
    laws = {k: overlap(v) for k,v in DESIGNS.items()}
    metrics = {k: rows_and_summary(v)[1] for k,v in DESIGNS.items()}
    assert laws["uniform"] == laws["one-visit"]
    assert laws["visible12"] == laws["hidden12"]
    sparse = metrics["sparse"]
    assert sparse["chap_bias_given_positive"] < sparse["chap_bias_all"]
    assert metrics["aligned"]["E_R"] > metrics["uniform"]["E_R"] > metrics["opposed"]["E_R"]
    assert metrics["aligned"]["chap_bias_all"] < metrics["uniform"]["chap_bias_all"] < metrics["opposed"]["chap_bias_all"]
    assert metrics["opposed"]["coverage95"] < F(95,100) and metrics["disjoint"]["coverage95"] == 0
    assert metrics["disjoint"]["lp_bias_given_positive"] is None and laws["disjoint"] == {0:1}
    for m in metrics.values():
        sum_products = sum(size * (p or 0) * (q or 0) for size,p,q in (
            (m["group_A"],m["inclusion1A"],m["inclusion2A"]),
            (m["N"]-m["group_A"],m["inclusion1B"],m["inclusion2B"])))
        assert m["E_R"] == sum_products
    assert interval(0,0,0) == (1,None)
    assert interval(8,8,0) == (26,None)
    lp, chap = estimates(346,184,49)
    assert (round(lp),round(chap)) == (1299,1283)
    assert interval(346,184,49) == (1049,1669)
    tails = {n: F(sum(w for k,w in hg_counts(n,346,184).items() if k >= 49),comb(n,184))
             for n in (1669,1670)}
    assert tails[1669] >= F(1,40) > tails[1670]
    return {str(n):float(t) for n,t in tails.items()}


def reopen(out):
    with (out/"repeats.csv").open() as f:
        trials = list(csv.DictReader(f))
    for row in trials:
        d = DESIGNS[row["case"]]
        first, second = (list(map(int,row[key].split())) for key in ("first_ids","second_ids"))
        assert len(set(first)) == len(first) == d.first
        assert len(set(second)) == len(second) == d.second
        assert all(0 <= n < d.population for n in first+second)
        assert len(set(first)&set(second)) == int(row["overlap"])
    with (out/"pmf.csv").open() as f:
        rows = list(csv.DictReader(f))
    for key in DESIGNS:
        data = [x for x in rows if x["case"]==key]
        assert sum(F(x["probability"]) for x in data) == 1
    return {"raw_repeats":len(trials), "exact_mass_rows":len(rows)}


if __name__ == "__main__":
    print(json.dumps({"homogeneous_grid":grid(), "named_pair_weighted_designs":named_set_checks(),
                      "FSA_upper_tail_crossing":registered(),
                      "reopened":reopen(Path(sys.argv[1]))}, indent=2))
