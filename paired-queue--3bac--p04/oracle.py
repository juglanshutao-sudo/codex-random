"""Exact finite-cohort expected mean waits for unit-mean exponential service."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys
from paired_queue import load_design


def expected_wait(customers, servers, rate):
    if servers >= customers:
        return 0.0
    p = [1.0]
    expected_sum = 0.0
    for arrival in range(customers):
        expected_sum += math.fsum(p[n] * (n - servers + 1) / servers for n in range(servers, len(p)))
        if arrival == customers - 1:
            break
        post = [0.0, *p]
        p = [0.0] * len(post)
        carry = 0.0
        for n in range(len(post) - 1, 0, -1):
            mass = post[n] + carry
            death = min(n, servers)
            total = rate + death
            p[n] = mass * (rate / total)
            carry = mass * (death / total)
        p[0] = carry
    return expected_sum / customers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="completed run directory")
    args = parser.parse_args()
    _, cases = load_design(args.results / "design.json")
    summaries = json.loads((args.results / "summary.json").read_text())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["condition", "arm", "exact_a", "exact_b", "exact_saving",
                     "estimate", "error_in_mcse", "inside_mean_ci95"])
    for case in cases:
        if case.service != "exponential":
            continue
        a = expected_wait(case.customers, case.servers_a, case.rate)
        b = expected_wait(case.customers, case.servers_b, case.rate)
        target = a - b
        for arm in ("common", "independent"):
            data = summaries[case.name][arm]
            se, interval = data["mcse"], data["mean_ci95"]
            z = (data["mean"] - target) / se if se else None
            inside = interval[0] <= target <= interval[1] if interval else None
            writer.writerow([case.name, arm, a, b, target, data["mean"], z, inside])


if __name__ == "__main__":
    main()
