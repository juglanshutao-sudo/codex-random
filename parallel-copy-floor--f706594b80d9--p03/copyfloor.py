"""Inspect an SSA edge or reproduce the exhaustive small-model experiment."""
import argparse
import json
import sys
from pathlib import Path

from moves import greedy, parse, scratch_count, simulate, snapshot, verify
from oracle import Oracle
from study import run_study


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def describe(names, goal, moves):
    n = len(names)
    verify(goal, moves)
    states = list(simulate(n, moves))
    labels = names + [f"@t{i}" for i in range(len(states[0]) - n)]
    return {"moves": len(moves), "scratch_used": scratch_count(n, moves),
            "locations": labels, "instructions": [[labels[d], labels[s]] for d, s in moves],
            "trace": [[labels[i] for i in state] for state in states], "verified": True}


def solve(doc):
    names, goal = parse(doc)
    plans = {"snapshot": snapshot(goal), "greedy": greedy(goal)}
    if len(names) <= 4:
        plans["bfs_one_slot"] = Oracle(len(names)).witness(goal)
        plans["bfs_zero_slots"] = Oracle(len(names), 0).witness(goal)
    schedules = {k: None if v is None else describe(names, goal, v) for k, v in plans.items()}
    return {"registers": names, "parallel_result": [names[i] for i in goal],
            "exact_search": len(names) <= 4, "schedules": schedules}


def render(report):
    names = report["registers"]
    print("Parallel exit   " + "   ".join(f"{d}=old({s})" for d, s in zip(names, report["parallel_result"])))
    for method, plan in report["schedules"].items():
        if plan is None:
            print(f"\n{method}: unreachable under this slot budget")
            continue
        print(f"\n{method}   {plan['moves']} mov   {plan['scratch_used']} scratch   exit verified")
        print("  locations    " + "  ".join(plan["locations"]))
        print("  entry        " + "  ".join(plan["trace"][0]))
        for i, ((dst, src), state) in enumerate(zip(plan["instructions"], plan["trace"][1:]), 1):
            print(f"  {i:2}  {dst} <- {src}    " + "  ".join(state))
    if report["exact_search"]:
        plans = report["schedules"]
        print(f"\nGreedy gap     {plans['greedy']['moves'] - plans['bfs_one_slot']['moves']} mov")
    else:
        print("\nExact search covers 1..4 registers; emitted schedules were checked symbolically.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("solve", help="trace one parallel assignment")
    inspect.add_argument("edge", type=Path, help="edge JSON path")
    inspect.add_argument("--json", action="store_true", help="emit machine-readable traces")
    study = commands.add_parser("study", help="regenerate raw results for all 288 targets")
    study.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "study":
            summary = run_study(args.out)
            print(f"Checked {sum(row['totals']['cases'] for row in summary)} parallel assignments in {args.out}")
        else:
            doc = json.loads(args.edge.read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_keys)
            report = solve(doc)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                render(report)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"copyfloor: {exc}\n")


if __name__ == "__main__":
    main()
