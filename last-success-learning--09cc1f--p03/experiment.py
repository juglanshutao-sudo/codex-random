"""Experiment driver. Outputs are deterministic functions of the experiment configuration."""
import csv
import gzip
import io
import itertools
import json
import math
import random
import statistics
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from learning import CURVES, POLICIES, curve, fit
from stopping import odds_threshold, optimal_value, suffix_scores

BUDGETS = (1, 4, 16, 64)
PAIRS = tuple(itertools.combinations(POLICIES, 2))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")


def csv_table(path, rows):
    with path.open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def compressed_csv(path):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
        with io.TextIOWrapper(gz, encoding="utf8", newline="") as stream:
            yield csv.writer(stream)


def interval(values, z):
    mean = statistics.mean(values)
    se = statistics.stdev(values) / math.sqrt(len(values))
    return mean, mean - z * se, mean + z * se


def mixture_example():
    components = [(1 / 3, [1.0, 0.0]), (2 / 3, [0.0, 1.0])]
    marginal = [sum(w * ps[i] for w, ps in components) for i in range(2)]
    actual = [sum(w * suffix_scores(ps)[0][i] for w, ps in components) for i in range(2)]
    model = odds_threshold(marginal)
    best = actual.index(max(actual))
    return dict(components=components, marginal=marginal, actual_scores=actual,
                independent_model_scores=suffix_scores(marginal)[0], marginal_threshold=model + 1,
                marginal_threshold_actual_win=actual[model], mixture_optimal_threshold=best + 1,
                mixture_optimal_win=actual[best])


def run(out, lengths, curves, budgets, repeats, radius, seed):
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)
    perf, hist, pairs, oracles, contrasts = [], [], [], [], {}
    z = statistics.NormalDist().inv_cdf(.975)
    family_z = statistics.NormalDist().inv_cdf(1 - .05 / (2 * 8))
    write_json(root / "config.json", dict(lengths=lengths, curves=curves, budgets=budgets,
               repeats=repeats, radius=radius, seed=seed, index_origin=1))
    with compressed_csv(root / "raw.csv.gz") as raw:
        raw.writerow(["n", "curve", "m", "rep",
                      *[f"t_{p}" for p in POLICIES], *[f"win_{p}" for p in POLICIES]])
        for n, name in itertools.product(lengths, curves):
            ps = curve(name, n)
            scores, zero = suffix_scores(ps)
            oracle = odds_threshold(ps)
            best = optimal_value(ps)
            if abs(scores[oracle] - best) > 1e-12:
                raise ArithmeticError("oracle/DP disagreement")
            oracles.append(dict(n=n, curve=name, probabilities=ps, odds_threshold=oracle + 1,
                                odds_win=scores[oracle], dp_win=best, no_success=zero))
            wins = {(m, p): [] for m in budgets for p in POLICIES}
            ts = {(m, p): Counter() for m in budgets for p in POLICIES}
            for rep in range(1, repeats + 1):
                rng = random.Random(f"last-success|{seed}|{n}|{name}|{rep}")
                history = [[int(rng.random() < p) for p in ps] for _ in range(max(budgets))]
                for m in budgets:
                    choices = fit(history[:m], radius)
                    values = [scores[choices[p]] for p in POLICIES]
                    raw.writerow([n, name, m, rep, *[choices[p] + 1 for p in POLICIES], *values])
                    for policy, value in zip(POLICIES, values):
                        wins[m, policy].append(value)
                        ts[m, policy][choices[policy] + 1] += 1
            for m in budgets:
                for p in POLICIES:
                    mean, low, high = interval(wins[m, p], z)
                    perf.append(dict(n=n, curve=name, m=m, policy=p, win=mean,
                                     low95=low, high95=high, oracle_win=best, gap=best - mean,
                                     no_success=zero))
                    for t, count in sorted(ts[m, p].items()):
                        hist.append(dict(n=n, curve=name, m=m, policy=p, threshold=t, count=count))
                for a, b in PAIRS:
                    # Pooled minus position is the pre-registered orientation.
                    if (a, b) == ("position", "pooled"):
                        a, b = b, a
                    diff = [x - y for x, y in zip(wins[m, a], wins[m, b])]
                    mean, low, high = interval(diff, z)
                    pairs.append(dict(n=n, curve=name, m=m, first=a, second=b, difference=mean,
                                      low95=low, high95=high))
                    if n == 48 and name in ("ramp", "spike") and m in BUDGETS and (a,b) == ("pooled","position"):
                        mean, lo, hi = interval(diff, family_z)
                        contrasts[name, m] = dict(curve=name, m=m, difference=mean, low=lo, high=hi)
    csv_table(root / "performance.csv", perf)
    csv_table(root / "thresholds.csv", hist)
    csv_table(root / "paired.csv", pairs)
    write_json(root / "oracles.json", oracles)
    write_json(root / "mixture.json", mixture_example())
    verdict = "outside_registered_design"
    confirmed, reversed_means = [], []
    if len(contrasts) == 8 and radius == 3 and repeats == 1024 and seed == 20261202:
        for m in BUDGETS:
            ramp, spike = contrasts["ramp", m], contrasts["spike", m]
            if ramp["difference"] > 0 > spike["difference"]:
                reversed_means.append(m)
            if ramp["low"] > 0 > spike["high"]:
                confirmed.append(m)
        verdict = ("supported" if confirmed else
                   "insufficient_precision" if reversed_means else "no_directional_reversal")
    result = dict(verdict=verdict, confirming_budgets=confirmed, directional_budgets=reversed_means,
                  family_alpha=0.05, approximate_normal_critical_value=family_z,
                  contrasts=list(contrasts.values()))
    write_json(root / "hypothesis.json", result)
    return dict(cells=len(lengths) * len(curves) * len(budgets),
                raw_rows=repeats * len(lengths) * len(curves) * len(budgets),
                verdict=verdict, confirming_budgets=confirmed)
