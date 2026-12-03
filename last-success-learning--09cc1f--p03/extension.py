"""Post hoc Yoshinaga–Kawase §4 comparison using the frozen V1 histories."""
import argparse
import csv
import gzip
import json
import math
import random
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from audit_results import audit
from experiment import compressed_csv, csv_table, interval, write_json
from learning import POLICIES, curve, fit
from stopping import odds_threshold, optimal_value, suffix_scores

EPSILONS = (.025, .10, .25)


def validate_epsilons(epsilons):
    if not epsilons or len(set(epsilons)) != len(epsilons) or any(not 0 < e < .5 for e in epsilons):
        raise ValueError("epsilons must be distinct numbers in (0, 0.5)")


def paper_thresholds(history, epsilons):
    """Qhat_(i+1) is the fraction of last-success positions at or before i."""
    last = sorted(next((i for i in reversed(range(len(bits))) if bits[i]), -1) for bits in history)
    return {e: max(0, last[math.ceil(len(last) * (1 / math.e + e)) - 1]) for e in epsilons}


def binomial_tail(m, k, q):
    if q in (0, 1):
        return float(q)
    if m <= 256:
        return math.fsum(math.comb(m, j) * q**j * (1-q)**(m-j) for j in range(k, m+1))
    terms = (math.lgamma(m + 1) - math.lgamma(j + 1) - math.lgamma(m - j + 1)
             + j * math.log(q) + (m-j) * math.log1p(-q) for j in range(k, m+1))
    return math.fsum(math.exp(x) for x in terms)


def exact_paper_score(ps, m, epsilon):
    scores, _ = suffix_scores(ps)
    rank = math.ceil(m * (1 / math.e + epsilon))
    # Probability the estimated threshold is <= i, based on the zero tail strictly after i.
    suffix_zero = 1.0
    cdf = [0.0] * len(ps)
    for i in reversed(range(len(ps))):
        cdf[i] = binomial_tail(m, rank, suffix_zero)
        suffix_zero *= 1 - ps[i]
    masses = [y-x for x, y in zip([0.0] + cdf[:-1], cdf)]
    return math.fsum(s * mass for s, mass in zip(scores, masses))


def boundary_cases(epsilons):
    cases = {"zero": [0.0]*8, "rare": [0.002]*8, "certain_last": [.1, 1., 0.]}
    rows = []
    for name, ps in cases.items():
        scores, zero = suffix_scores(ps)
        odds = odds_threshold(ps)
        for e in epsilons:
            rows.append(dict(case=name, probabilities=ps, m=16, epsilon=e, no_success=zero,
                             odds_threshold=odds+1, odds_win=scores[odds], dp_win=optimal_value(ps),
                             exact_multisample_win=exact_paper_score(ps, 16, e)))
    return rows


def run_extension(base, out, epsilons):
    validate_epsilons(epsilons)
    if base.resolve() == out.resolve():
        raise ValueError("use a separate directory for the post hoc results")
    verified = audit(base)
    config = json.loads((base / "config.json").read_text())
    with gzip.open(base / "raw.csv.gz", "rt", newline="") as file:
        raw = {(int(r["n"]), r["curve"], int(r["m"]), int(r["rep"])): r for r in csv.DictReader(file)}
    out.mkdir(parents=True, exist_ok=True)
    z = statistics.NormalDist().inv_cdf(.975)
    performance, paired = [], []
    with compressed_csv(out / "multisample_raw.csv.gz") as writer:
        writer.writerow(["n", "curve", "m", "rep", "epsilon", "threshold", "win"])
        for n in config["lengths"]:
            for name in config["curves"]:
                ps = curve(name, n)
                scores, zero = suffix_scores(ps)
                best = optimal_value(ps)
                if abs(scores[odds_threshold(ps)] - best) > 1e-12:
                    raise ValueError("odds and Bellman oracle disagree")
                wins = {(m, e): [] for m in config["budgets"] for e in epsilons}
                old_wins = {(m, p): [] for m in config["budgets"] for p in POLICIES}
                for rep in range(1, config["repeats"] + 1):
                    rng = random.Random(f"last-success|{config['seed']}|{n}|{name}|{rep}")
                    data = [[int(rng.random() < p) for p in ps] for _ in range(max(config["budgets"]))]
                    for m in config["budgets"]:
                        history = data[:m]
                        archived = raw[n, name, m, rep]
                        for p, t in fit(history, config["radius"]).items():
                            if t + 1 != int(archived[f"t_{p}"]) or scores[t] != float(archived[f"win_{p}"]):
                                raise ValueError(f"history does not replay V1 observation: {(n,name,m,rep,p)}")
                            old_wins[m, p].append(scores[t])
                        for e, t in paper_thresholds(history, epsilons).items():
                            wins[m, e].append(scores[t])
                            writer.writerow([n, name, m, rep, e, t+1, scores[t]])
                for (m, e), observations in wins.items():
                    mean, lo, hi = interval(observations, z)
                    exact = exact_paper_score(ps, m, e)
                    performance.append(dict(n=n, curve=name, m=m, epsilon=e, mean_win=mean,
                                            low95=lo, high95=hi, exact_win=exact, oracle=best,
                                            exact_gap=best-exact, no_success=zero))
                    for p in POLICIES:
                        diffs = [a-b for a,b in zip(observations, old_wins[m,p])]
                        diff, lower, upper = interval(diffs, z)
                        paired.append(dict(n=n, curve=name, m=m, epsilon=e, comparator=p,
                                           difference=diff, low95=lower, high95=upper))
    csv_table(out / "multisample.csv", performance)
    csv_table(out / "paired.csv", paired)
    write_json(out / "boundaries.json", boundary_cases(epsilons))
    summary = dict(analysis="post_hoc", epsilons=epsilons, source_config=config,
                   source_verified_verdict=verified["verified_verdict"], source_raw_rows=len(raw),
                   threshold_score_replays=len(raw)*len(POLICIES), settings=len(performance),
                   raw_rows=len(raw)*len(epsilons), paired_rows=len(paired))
    write_json(out / "manifest.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epsilons", type=float, nargs="+", default=EPSILONS)
    args = parser.parse_args()
    try:
        result = run_extension(args.base, args.out, args.epsilons)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
