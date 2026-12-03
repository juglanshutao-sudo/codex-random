"""Literature review falsification tests. Run from any directory inside the Git checkout."""
import csv
import itertools
import json
import math
import subprocess
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

COMMIT = "1365eab24d3d32966e9dfce4c48ca516eeae61ca"
NAMES = ["stop-count", "pairflip-ledger", "count-canopy", "period-braid"]
HERE = Path(__file__).resolve().parent


def frozen(slot, filename):
    project = f"{NAMES[slot - 1]}--4870ed28--p{slot:02d}"
    return subprocess.check_output(["git", "show", f"{COMMIT}:{project}/{filename}"], cwd=HERE)


def module(slot, filename):
    namespace = {}
    exec(compile(frozen(slot, filename), filename, "exec"), namespace)
    return namespace


def p01():
    impl = module(1, "stopcount.py")
    outputs = []
    for r, cap in [(2, 5), (3, 7), (4, 8)]:
        for p in (F(1, 8), F(3, 8), F(1, 2), F(7, 8)):
            endpoint = Counter()
            first_success = Counter()
            for path in itertools.product((0, 1), repeat=cap):
                mass = p**sum(path) * (1-p)**(cap-sum(path))
                k = 0
                for t, bit in enumerate(path, 1):
                    k += bit
                    if k == r or t == cap:
                        reason = "hit" if k == r else "cap"
                        break
                endpoint[t, k, reason] += mass
                first_success[t, k, reason] += path[0]*mass
            confidence = F(7, 8)
            cutoff = (1-confidence)/2
            rows, summary = impl["analyze"]("capped", r, float(p), cap=cap, confidence=float(confidence))
            coverage = F()
            tightened = []
            for row in rows:
                key = (row["t"], row["k"], row["reason"])
                score = F(key[1], key[0])
                left = sum(w for (t,k,_),w in endpoint.items() if F(k,t) <= score)
                right = sum(w for (t,k,_),w in endpoint.items() if F(k,t) >= score)
                covered = min(left, right) >= cutoff
                assert covered == row["stop_covers"]
                assert abs(float(endpoint[key])-row["mass"]) < 1e-14
                assert abs(float(first_success[key]/endpoint[key])-row["conditional"]) < 1e-14
                assert row["fixed_cp_hi"]+1e-13 >= row["stop_hi"]
                if row["fixed_cp_hi"] - row["stop_hi"] > 1e-9:
                    tightened.append(key)
                if covered:
                    coverage += endpoint[key]
            assert coverage >= confidence and abs(float(coverage)-summary["cover_stop"]) < 1e-14
            outputs.append(dict(r=r, cap=cap, p=str(p), paths=2**cap, coverage=str(coverage),
                                mass=str(sum(endpoint.values())), strict_upper_count=len(tightened),
                                exact_conditional_bias=str(sum(first_success.values())-p)))
    equal_cost = {}
    for design in ("fixed", "inverse"):
        _, metrics = impl["analyze"](design, 3, .5, cap=6, limit=120)
        equal_cost[design] = {name:metrics[name] for name in
                              ("mean_trials","mse_proportion","mse_conditional","tail_mass")}
    assert equal_cost["inverse"]["mean_trials"] == equal_cost["fixed"]["mean_trials"] == 6
    assert abs(equal_cost["fixed"]["mse_proportion"] - 1/24) < 1e-14
    return {"path_checks":outputs,"r3_p_half_equal_cost":equal_cost}


def matchings(ids):
    if not ids:
        yield []
        return
    for j in range(1, len(ids)):
        for rest in matchings(ids[1:j]+ids[j+1:]):
            yield [(ids[0], ids[j]), *rest]


def p02():
    impl = module(2, "pairflip.py")
    values = (0,0,1,1,1,3,4,6,7,9)
    m = len(values)//2
    alpha = F(1,10)
    all_scores = Counter(2*sum(values[i] for i in subset)-sum(values)
                         for subset in itertools.combinations(range(2*m),m))
    def extreme(hist, score):
        return F(sum(n for s,n in hist.items() if abs(s) >= abs(score)),sum(hist.values()))
    balanced_extreme = {s for s in all_scores if extreme(all_scores,s) <= alpha}
    true_counts = Counter()
    risk_hist = Counter()
    max_paired = F()
    for matching in matchings(tuple(range(2*m))):
        pairs = [[values[i], values[j]] for i,j in matching]
        hist = Counter(sum(pair[c]-pair[1-c] for pair,c in zip(pairs,assignment))
                       for assignment in itertools.product((0,1), repeat=m))
        n = sum(hist.values())
        risks = {method:F(sum(h for score,h in hist.items() if score in extreme_set),n)
                 for method,extreme_set in (
                     ("balanced_risk",balanced_extreme),("paired_risk",{s for s in hist if extreme(hist,s)<=alpha}))}
        result = impl["rejection_rates"](impl["profile"](pairs), alpha)
        assert risks == result
        assert risks["paired_risk"] <= alpha
        risk_hist[str(risks["balanced_risk"])] += 1
        max_paired = max(max_paired, risks["paired_risk"])
        true_counts.update(hist)
    totals = sum(true_counts.values()), sum(all_scores.values())
    assert all(F(true_counts[s], totals[0]) == F(count,totals[1]) for s,count in all_scores.items())
    return dict(values=values, alpha=str(alpha), labelled_matchings=sum(risk_hist.values()), total_pair_assignments=totals[0],
                marginal_denominator=totals[1], marginal_balanced_risk=str(F(sum(all_scores[s] for s in balanced_extreme),totals[1])),
                conditional_balanced_risk_hist=dict(sorted(risk_hist.items())), maximum_correct_risk=str(max_paired))


def p03():
    impl = module(3, "canopy.py")
    a,b = (6,6,1,1,1,1),(8,2,2,2,2)
    def enumerate_richness(counts):
        labels = [i for i,c in enumerate(counts) for _ in range(c)]
        return [F(sum(len(set(sample)) for sample in itertools.combinations(labels,m)),math.comb(len(labels),m))
                for m in range(len(labels)+1)]
    da,db = enumerate_richness(a),enumerate_richness(b)
    deltas = [x-y for x,y in zip(da,db)]
    for m,d in enumerate(deltas):
        assert impl["expectation"](a,m)-impl["expectation"](b,m)==d
    exact_intervals = list(impl["intervals"](a,b))
    assert [s[:3] for s in exact_intervals] == [(0,1,0),(2,4,1),(5,10,-1),(11,16,1)]
    def richness_distribution(counts, m):
        ways = Counter({(0, 0):1})
        for n in counts:
            next_ways = Counter()
            for (drawn, seen), weight in ways.items():
                for picked in range(min(n, m-drawn)+1):
                    next_ways[drawn+picked, seen+int(picked>0)] += weight*math.comb(n,picked)
            ways = next_ways
        return {seen:n for (drawn,seen),n in ways.items() if drawn==m}
    ha,hb = richness_distribution([68]*6+[8]*24,36), richness_distribution([20]*18,36)
    joint = Counter()
    for i,wi in ha.items():
        for j,wj in hb.items():
            joint[(i>j)-(i<j)] += wi*wj
    total = math.comb(600,36)*math.comb(360,36)
    assert sum(joint.values())==total
    return dict(a=a,b=b, subsets_per_table=2**16, all_exact_differences=list(map(str,deltas)),
                exact_intervals=exact_intervals, r08_d36_sign_probabilities={str(s):float(F(w,total)) for s,w in sorted(joint.items())})


def p04():
    import numpy as np
    impl = module(4,"braid.py")
    outputs = []
    for k in (4,5,6,7):
        for form in ("williams","cyclic"):
            schedule = impl["schedule"](k,form)
            schedule *= 2*k//len(schedule)
            for depth in sorted({1,2,3,k}):
                cells = [(s,p,t,row[p-1] if p else -1) for s,row in enumerate(schedule)
                         for p,t in enumerate(row[:depth])]
                x = np.array([[int(s==v) for v in range(2*k)]+[int(p==v) for v in range(k)]
                              +[int(t==v) for v in range(k)]+[int(r==v) for v in range(k)] for s,p,t,r in cells])
                targets = []
                residuals = []
                for first,last in itertools.combinations(range(k),2):
                    c = np.zeros(x.shape[1])
                    c[3*k+first], c[3*k+last] = -1,1
                    w = np.linalg.lstsq(x.T, c, rcond=None)[0]
                    norm = float(np.linalg.norm(x.T@w-c))
                    residuals.append(norm)
                    identified = norm < 1e-9
                    target = impl["contrast_weights"](cells,k,True,first,last)
                    assert (target is not None) == identified
                    if identified:
                        assert np.linalg.norm(np.array(target)-w) < 1e-8
                        targets.append([first,last])
                outputs.append(dict(k=k,design=form,retained_periods=depth,estimable_pairs=targets,
                                    residual_range=[min(residuals),max(residuals)]))
    return {"numpy":np.__version__,"data":outputs}


if __name__ == "__main__":
    slot = int(sys.argv[1])
    value = [p01,p02,p03,p04][slot-1]()
    print(json.dumps({"commit":COMMIT,"slot":slot,"result":value},indent=2))
