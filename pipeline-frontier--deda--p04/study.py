"""Reproduce the frozen study and display or export a single paired input trace."""
import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
import sys

from inventory import CHANGE, PERIOD, POLICIES, SCENARIOS, WARMUP, demand_path, metrics, simulate

LEADS = ((1, 1), (2, 3), (4, 5))
BUFFERS = (0, 4, 8, 12)
SEEDS = range(24)
T23 = 2.068657610


def write_rows(target, rows):
    writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        write_rows(stream, rows)


def paired_interval(delta):
    avg = mean(delta)
    width = T23 * stdev(delta) / sqrt(len(delta))
    return {"mean": avg, "low": avg-width, "high": avg+width}


def mark_fronts(points):
    for p in points:
        p["front"] = int(not any(
            q["fill"] >= p["fill"] and q["cost"] <= p["cost"]
            and (q["fill"] > p["fill"] or q["cost"] < p["cost"])
            for q in points))


def run_study(out):
    out.mkdir(parents=True, exist_ok=True)
    observations, summary, comparisons, paired_raw = [], [], [], []
    for scenario in SCENARIOS:
        paths = [demand_path(scenario, s) for s in SEEDS]
        for retail_lead, supply_lead in LEADS:
            points = []
            for buffer in BUFFERS:
                groups = {name: [] for name in POLICIES}
                for seed, (history, demand) in zip(SEEDS, paths):
                    pair = {}
                    for policy in POLICIES:
                        series = list(simulate(history, demand, policy, retail_lead, supply_lead, buffer))
                        result = metrics(series[WARMUP:])
                        shock = metrics(series[CHANGE:CHANGE+PERIOD])
                        pair[policy] = (result, shock)
                        groups[policy].append(result)
                        observations.append(dict(scenario=scenario, store_lead=retail_lead,
                            source_lead=supply_lead, buffer=buffer, seed=seed, policy=policy,
                            **result, shock_fill=shock["fill"], shock_cost=shock["cost"]))
                    if (retail_lead, supply_lead, buffer) == (2, 3, 4):
                        base, base_shock = pair["mean"]
                        alt, alt_shock = pair["seasonal"]
                        paired_raw.append(dict(scenario=scenario, seed=seed, fill=alt["fill"]-base["fill"],
                            cost=alt["cost"]-base["cost"], shock_fill=alt_shock["fill"]-base_shock["fill"],
                            shock_cost=alt_shock["cost"]-base_shock["cost"]))
                for name, records in groups.items():
                    points.append(dict(scenario=scenario, store_lead=retail_lead,
                        source_lead=supply_lead, buffer=buffer, policy=name,
                        **{k: mean(r[k] for r in records) for k in records[0]}))
            mark_fronts(points)
            summary.extend(points)
        deltas = [r for r in paired_raw if r["scenario"] == scenario]
        comparisons.append({"scenario": scenario, **{k: paired_interval([r[k] for r in deltas])
            for k in ("fill", "cost", "shock_fill", "shock_cost")}})
    first_failure = next((r for r in paired_raw if r["scenario"] == "flip"
        and (r["shock_cost"] > 0 or r["shock_fill"] < 0)), None)
    primary = next(r for r in comparisons if r["scenario"] == "season")
    result = {"primary": primary, "H1_supported": primary["fill"]["low"] > 0 and primary["cost"]["high"] < 0,
        "H2_counterexample": first_failure, "comparisons": comparisons}
    for fname, records in (("seeds.csv", observations), ("frontier.csv", summary), ("paired.csv", paired_raw)):
        save_csv(out / fname, records)
    (out / "study.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name in ("seeds.csv", "frontier.csv", "paired.csv", "study.json"):
        print(hashlib.sha256((out / name).read_bytes()).hexdigest(), name)


def positive(value):
    n = int(value)
    if not 1 <= n <= 1000:
        raise argparse.ArgumentTypeError("choose an integer from 1 to 1000")
    return n


def nonnegative(value):
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("choose a nonnegative integer")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("study", help="run the complete paired grid").add_argument("directory", type=Path)
    trace = sub.add_parser("trace", help="write a per-period flow ledger in CSV")
    trace.add_argument("--scenario", choices=SCENARIOS, default="flip")
    trace.add_argument("--policy", choices=POLICIES, default="seasonal")
    trace.add_argument("--seed", type=int, default=0)
    trace.add_argument("--store-lead", type=positive, default=2)
    trace.add_argument("--source-lead", type=positive, default=3)
    trace.add_argument("--buffer", type=nonnegative, default=4)
    args = parser.parse_args()
    if args.command == "study":
        run_study(args.directory)
    else:
        data = demand_path(args.scenario, args.seed)
        rows = simulate(*data, args.policy, args.store_lead, args.source_lead, args.buffer)
        write_rows(sys.stdout, [asdict(r) for r in rows])


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        sys.exit(f"I/O error: {error}")
