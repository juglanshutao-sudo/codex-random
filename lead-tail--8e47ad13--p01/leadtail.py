"""Exact and paired simulation study of demand in an isolated replenishment window."""
import argparse
import csv
import json
import math
import random
import re
import tempfile
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
from statistics import NormalDist, mean, stdev


def integer(value):
    return type(value) is int


def read_law(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("a count table must be a nonempty list")
    counts = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError("expected [nonnegative outcome, positive count]")
        outcome, count = row
        if not integer(outcome) or outcome < 0 or not integer(count) or count < 1:
            raise ValueError("outcomes and counts must be nonnegative and positive integers respectively")
        if outcome in counts:
            raise ValueError(f"duplicate outcome {outcome}")
        counts[outcome] = count
    total = sum(counts.values())
    return {k: Fraction(v, total) for k, v in sorted(counts.items())}


def parse(doc):
    if not isinstance(doc, dict) or set(doc) != {"demand", "lead_times", "targets", "cycles", "seeds"}:
        raise ValueError("expected demand, lead_times, targets, cycles, seeds")
    demand = read_law(doc["demand"])
    lead = doc["lead_times"]
    if not isinstance(lead, dict) or len(lead) != 2 or not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", k) for k in lead):
        raise ValueError("supply exactly two distinct named lead-time tables (ASCII identifiers)")
    laws = {name: read_law(rows) for name, rows in lead.items()}
    if not isinstance(doc["targets"], list) or not doc["targets"] or not all(isinstance(t, str) for t in doc["targets"]):
        raise ValueError("targets must be quoted probabilities, e.g. [\"0.95\"]")
    targets = [Fraction(t) for t in doc["targets"]]
    if any(not 0 < float(t) < 1 for t in targets) or len(targets) != len(set(targets)):
        raise ValueError("targets must be distinct and in (0,1) at floating-point precision")
    cycles, seeds = doc["cycles"], doc["seeds"]
    if not integer(cycles) or cycles < 1:
        raise ValueError("cycles must be a positive integer")
    if not isinstance(seeds, list) or len(seeds) < 2 or not all(integer(s) and s >= 0 for s in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("supply at least two distinct nonnegative integer seeds")
    return demand, laws, targets, cycles, seeds


def moments(pmf):
    mu = sum(x * p for x, p in pmf.items())
    return mu, sum((x - mu) ** 2 * p for x, p in pmf.items())


def convolve(left, right):
    result = Counter()
    for x, px in left.items():
        for y, py in right.items():
            result[x + y] += px * py
    return result


def compound(demand, lead):
    conditional = {0: Fraction(1)}
    mixed = Counter()
    for day in range(max(lead) + 1):
        if day:
            conditional = convolve(conditional, demand)
        if day in lead:
            for quantity, p in conditional.items():
                mixed[quantity] += p * lead[day]
    return dict(sorted(mixed.items()))


def service(distribution, stock):
    return sum((p for x, p in distribution.items() if x <= stock), Fraction())


def quantile(pmf, target):
    cumulative = Fraction()
    for x, p in sorted(pmf.items()):
        cumulative += p
        if cumulative >= target:
            return x
    raise ValueError("target exceeds total probability")


def normal_stock(demand, lead, target):
    mu, var = moments(demand)
    days, day_var = moments(lead)
    sigma = math.sqrt(days * var + mu ** 2 * day_var)
    return max(0, math.ceil(mu * days + NormalDist().inv_cdf(float(target)) * sigma))


class Sampler:
    """Integer inverse transform on [0, denominator) with exclusive cutoffs."""
    def __init__(self, pmf, denominator):
        self.values = sorted(pmf)
        self.cutoffs = list(accumulate(int(pmf[x] * denominator) for x in self.values))

    def at(self, ticket):
        return self.values[bisect_right(self.cutoffs, ticket)]


def denominator(laws):
    return math.lcm(*(p.denominator for law in laws for p in law.values()))


def paired_histograms(demand, laws, cycles, seed):
    random_stream = random.Random(seed)
    lead_den = denominator(laws.values())
    demand_den = denominator([demand])
    leads = {name: Sampler(law, lead_den) for name, law in laws.items()}
    daily = Sampler(demand, demand_den)
    max_days = max(max(law) for law in laws.values())
    hist = {name: Counter() for name in laws}
    for _ in range(cycles):
        ticket = random_stream.randrange(lead_den)
        path = [0]
        for _ in range(max_days):
            path.append(path[-1] + daily.at(random_stream.randrange(demand_den)))
        for name, sampler in leads.items():
            hist[name][path[sampler.at(ticket)]] += 1
    return hist


def csv_file(directory, name, fields, rows):
    with (directory / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(rows)


def run(doc, out):
    demand, laws, targets, cycles, seeds = parse(doc)
    if out.exists():
        raise ValueError(f"choose a new output directory: {out}")
    exact = {name: compound(demand, law) for name, law in laws.items()}
    samples = {s: paired_histograms(demand, laws, cycles, s) for s in seeds}
    rows, comparisons = [], []
    first, second = laws
    for t in targets:
        matched = {}
        for name, law in laws.items():
            pmf = exact[name]
            baseline = normal_stock(demand, law, t)
            optimal = quantile(pmf, t)
            counts = [sum(n for x, n in h[name].items() if x <= baseline) for h in samples.values()]
            empirical = sum(counts) / (cycles * len(seeds))
            matched[name] = [n / cycles for n in counts]
            rows.append((name, t, baseline, service(pmf, baseline), f"{empirical:.8f}",
                         optimal, service(pmf, optimal - 1), service(pmf, optimal)))
        diffs = [a-b for a,b in zip(matched[first], matched[second])]
        r1 = normal_stock(demand, laws[first], t)
        r2 = normal_stock(demand, laws[second], t)
        exact_diff = service(exact[first], r1) - service(exact[second], r2)
        comparisons.append((first, second, t, r1, r2, exact_diff, f"{mean(diffs):.8f}",
                            f"{stdev(diffs)/math.sqrt(len(seeds)):.8f}"))
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staging = Path(temp) / "results"
        staging.mkdir()
        csv_file(staging, "policy.csv", ("law","target","normal_r","service_normal","mc_service","exact_r","service_before","service_exact"),rows)
        csv_file(staging, "comparison.csv", ("first","second","target","r_first","r_second","exact_gap","mc_gap","mc_paired_se"), comparisons)
        csv_file(staging, "moments.csv", ("law","mean_L","variance_L","mean_S","variance_S"),
                 ((n,*moments(laws[n]),*moments(exact[n])) for n in laws))
        csv_file(staging, "curves.csv", ("law","units","probability","service"),
                 ((n,x,pmf.get(x,0),service(pmf,x)) for n,pmf in exact.items() for x in range(max(pmf)+1)))
        csv_file(staging, "replicates.csv", ("seed","law","units","cycles"),
                 ((s,n,x,k) for s,h in samples.items() for n,counts in h.items() for x,k in sorted(counts.items())))
        staging.rename(out)
    print("law  target  normal_r  exact_service  simulated  exact_r")
    for n, t, baseline, srv, empirical, quant, _, _ in rows:
        print(f"{n:4} {float(t):7.2%} {baseline:8} {float(srv):13.4%} {float(empirical):9.4%} {quant:8}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON study design")
    parser.add_argument("output", type=Path, help="new results directory under an existing parent")
    args = parser.parse_args()
    try:
        run(json.loads(args.input.read_text(encoding="utf-8")), args.output)
    except (ValueError, ZeroDivisionError, OSError, OverflowError) as exc:
        parser.exit(2, f"leadtail: {exc}\n")


if __name__ == "__main__":
    main()
