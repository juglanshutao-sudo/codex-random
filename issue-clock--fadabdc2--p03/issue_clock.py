"""Read a topologically listed JSON graph and explain its instruction schedules."""
import argparse
import json
import sys
from pathlib import Path

from machine import MIXED, POLICIES, UNIT, schedule, structure, validate
from oracle import exact
from replay import replay


def analyze(graph, latency, budget, include_exact=False):
    validate(graph, latency, budget)
    report = {"latencies": latency, "budget": budget,
              "lower_bound": max(len(graph), max(structure(graph, latency)[1])),
              "schedules": {}}
    for policy in POLICIES:
        trace = schedule(graph, latency, budget, policy)
        report["schedules"][policy] = replay(graph, latency, trace, budget)
    if include_exact:
        reference = exact(graph, latency)
        for point in reference["frontier"]:
            checked = replay(graph, latency, point["trace"], budget)
            if (checked["makespan"], checked["peak"]) != (point["makespan"], point["peak"]):
                raise ValueError("exact trace disagrees with independent replay")
        report["exact"] = reference
    return report


def main():
    if sys.argv[1:2] in (["query"], ["check"]):
        from hard_budget import main as budget_main
        return budget_main(sys.argv[1:])
    p = argparse.ArgumentParser(description=__doc__, epilog=
        "For exact hard caps and shared units, use 'query --help' or 'check --help'.")
    p.add_argument("graph", type=Path, help="JSON object with a nodes array")
    p.add_argument("--budget", type=int, default=2)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--model", choices=("unit", "mixed"), default="mixed")
    group.add_argument("--latencies", help="override using a complete JSON operation-to-cycles map")
    p.add_argument("--exact", action="store_true", help="enumerate every order on up to 8 nodes")
    p.add_argument("--json", action="store_true", help="emit events, objective scores, and output values as JSON")
    args = p.parse_args()
    try:
        data = json.loads(args.graph.read_text())
        if not isinstance(data, dict) or "nodes" not in data:
            raise ValueError("input must be an object containing nodes")
        latency = json.loads(args.latencies) if args.latencies else {"unit": UNIT, "mixed": MIXED}[args.model]
        result = analyze(data["nodes"], latency, args.budget, args.exact)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print(f"Budget {args.budget}  ·  schedule lower bound {result['lower_bound']} cycles")
    print("policy     cycles  peak  idle  drain   issue cycle → node")
    for policy, row in result["schedules"].items():
        sequence = " ".join(f"{v['issue']}→{v['node']}" for v in row["events"])
        print(f"{policy:9} {row['makespan']:6} {row['peak']:5} {row['internal_stalls']:5} "
              f"{row['trailing_stalls']:5}   {sequence}")
    if "exact" in result:
        points = [(v["makespan"], v["peak"]) for v in result["exact"]["frontier"]]
        print(f"Exact frontier (cycles, peak) {points} across {result['exact']['orders']} legal orders")


if __name__ == "__main__":
    main()
