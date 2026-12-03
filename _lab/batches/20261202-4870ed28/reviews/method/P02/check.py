"""Independent enumeration from the declared outcomes, including unattainable T."""
import csv
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frozen import cli, frozen, rows


def histograms(pairs):
    m = len(pairs)
    flat = [x for pair in pairs for x in pair]
    def stat(indices):
        return 2*sum(flat[i] for i in indices) - sum(flat)
    signed = Counter(stat(2*i+b for i,b in enumerate(bits)) for bits in product(range(2), repeat=m))
    balanced = Counter(stat(indices) for indices in combinations(range(2*m), m))
    return signed, balanced


def tail(h, observed):
    return sum(n for score, n in h.items() if abs(score) >= abs(observed))


def size(actual, reference, alpha):
    return F(sum(n for score,n in actual.items() if F(tail(reference, score), reference.total()) <= alpha),
             actual.total())


with frozen("P02") as src:
    spec = json.loads((src/"examples/study.json").read_text())
    saved = {(r["case"], int(r["score"])):r for r in rows(src/"evidence/distribution.csv")}
    nchecked = 0
    zero_ps = []
    risk_rows = rows(src/"evidence/risk.csv")
    for case, pairs in spec["cases"].items():
        actual, pooled = histograms(pairs)
        for score in actual.keys() | pooled.keys():
            row = saved[case, score]
            for key, hist in (("paired",actual), ("balanced",pooled)):
                assert int(row[key+"_count"]) == hist[score]
                assert int(row[key+"_tail"]) == tail(hist, score)
                assert F(row[key+"_p"]) == F(tail(hist, score), hist.total())
            if F(row["paired_p"]) == 0:
                zero_ps.append((case, score))
            nchecked += 1
        for row in (r for r in risk_rows if r["case"] == case):
            alpha = F(row["alpha"])
            assert size(actual, actual, alpha) == F(row["paired_risk"]) <= alpha
            assert size(actual, pooled, alpha) == F(row["balanced_risk"])
        print("case",case,"at_alpha=.05",size(actual,actual,F(1,20)),size(actual,pooled,F(1,20)))
    assert nchecked == len(saved)
    print("independent full labelled enumeration:", nchecked, "score rows;",len(risk_rows),"risk rows")
    print("unattainable paired scores with exported p=0:",len(zero_ps),"first=",zero_ps[0])
    matched_total = 0
    weighted_risk = F(0)
    for d in (1,3,5,7):
        n = (7-d)//2
        undirected_matchings = math.comb(7,d)**2 * math.factorial(d) * math.prod(range(1,2*n,2))**2
        actual, pooled = histograms([[0,1]]*d+[[0,0]]*n+[[1,1]]*n)
        risk = size(actual,pooled,F(1,20))
        matched_total += undirected_matchings
        weighted_risk += risk * undirected_matchings
        print("discordant_pairs=",d,"labelled_pairings=",undirected_matchings,"conditional_pooled_size=",risk)
    assert matched_total == math.prod(range(1,14,2))
    assert weighted_risk/matched_total == size(pooled,pooled,F(1,20))
    print("uniformly random pair formation, pooled size=",weighted_risk/matched_total,"matching_count=",matched_total)
    one = src.parent/"constant.json"
    one.write_text(json.dumps({"pairs":[[4,4],[4,4]],"treated":["L","R"]}))
    edge = json.loads(cli(src,"run.py","inspect",one,"--alpha","1").stdout)
    print("all tied at CLI-accepted alpha=1:",edge["sharp_null_rejection_rates"])
