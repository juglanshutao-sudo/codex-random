"""Post-review concentration and service-variance experiment, independent of H1/H2."""
import argparse
import csv
from collections import defaultdict
from math import floor, isfinite, log, sqrt
from pathlib import Path
from statistics import mean, stdev

from dispatch import Job, POLICIES, simulate, workload
from run import MEASURE, SEEDS, SERVERS, WARMUP

LAWS = ("constant", "exponential", "two_point")
INTERVALS = (0, 4)
BIN = 4
HEADER = ("seed", "law", "rho", "period", "policy", "servers", "warmup", "n",
          "grid_width", "same_server_pairs", "eligible_pairs", "mean_wait")


class RoutingPairs:
    """Consume trace rows in arrival order; ignore the entire warmup prefix."""
    def __init__(self, warmup):
        self.warmup = warmup
        self.previous = None
        self.same = self.eligible = 0

    def observe(self, index, at, server):
        if index < self.warmup:
            return
        cell = floor(at / BIN)
        if self.previous is not None and cell == self.previous[0]:
            self.eligible += 1
            self.same += server == self.previous[1]
        self.previous = (cell, server)

    def writerow(self, row):
        index, _, at, _, _, _, _, _, server, _, _, _ = row
        self.observe(index, at, server)


def service_jobs(base, law):
    if law == "exponential":
        return base
    if law == "constant":
        return [Job(j.at, 1.0, j.order) for j in base]
    if law == "two_point":
        boundary = log(10)
        return [Job(j.at, 7.75 if j.service > boundary else .25, j.order) for j in base]
    raise ValueError(f"unknown law {law}")


def collect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "sensitivity.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for seed in SEEDS:
            base = workload(seed, SERVERS, .85, WARMUP + MEASURE)
            for law in LAWS:
                jobs = service_jobs(base, law)
                for period in INTERVALS:
                    for policy in POLICIES:
                        pairs = RoutingPairs(WARMUP)
                        result = simulate(jobs, SERVERS, period, policy, WARMUP, pairs)
                        writer.writerow((seed, law, .85, period, policy, SERVERS, WARMUP, MEASURE,
                                         BIN, pairs.same, pairs.eligible, result["mean_wait"]))


def ci(sample):
    center = mean(sample)
    margin = 2.0930240544 * stdev(sample) / sqrt(len(sample))
    return f"{center:.6f} [{center-margin:.6f}, {center+margin:.6f}]"


def summarize(folder):
    results = defaultdict(dict)
    denominators, random_counts = {}, {}
    with (folder / "sensitivity.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != HEADER:
            raise ValueError("incorrect sensitivity header")
        for r in reader:
            line = reader.line_num
            seed, period = int(r["seed"]), int(r["period"])
            law, policy = r["law"], r["policy"]
            num, den = int(r["same_server_pairs"]), int(r["eligible_pairs"])
            wait = float(r["mean_wait"])
            if (None in r or seed not in SEEDS or law not in LAWS or policy not in POLICIES
                    or period not in INTERVALS or float(r["rho"]) != .85
                    or int(r["servers"]) != SERVERS or int(r["warmup"]) != WARMUP
                    or int(r["n"]) != MEASURE or int(r["grid_width"]) != BIN
                    or not 0 <= num <= den < MEASURE or den == 0 or not isfinite(wait) or wait < 0):
                raise ValueError(f"line {line}: out-of-design values")
            arm = results[law, period, policy]
            if seed in arm:
                raise ValueError(f"line {line}: duplicate seed in arm")
            if denominators.setdefault(seed, den) != den:
                raise ValueError(f"line {line}: paired grid denominators differ")
            if policy == "random" and random_counts.setdefault(seed, num) != num:
                raise ValueError(f"line {line}: random baseline changed assignments")
            arm[seed] = (num / den, wait)
    lines = ["V3 事后诊断，ρ=.85，浓度为每种子同格相邻同台率的均值及95%区间",
             "law          Δ  policy   same-server rate [95% CI]              mean wait"]
    for law in LAWS:
        for period in INTERVALS:
            for policy in POLICIES:
                arm = results[law, period, policy]
                if set(arm) != set(SEEDS):
                    raise ValueError(f"missing seeds in {(law, period, policy)}")
                rates, waits = zip(*(arm[s] for s in SEEDS))
                lines.append(f"{law:12} {period}  {policy:6}   {ci(rates):36}  {mean(waits):.6f}")
            g, t = (results[law, period, p] for p in ("global", "two"))
            lines.append(f"  paired global - two mean wait: {ci([g[s][1]-t[s][1] for s in SEEDS])}")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "summarize"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "run":
            collect(args.directory)
        print(summarize(args.directory))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
