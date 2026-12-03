"""Inspect an SSA edge or reproduce the exhaustive small-model experiment."""
import argparse
import json
from pathlib import Path

from moves import greedy, parse, scratch_count, simulate, snapshot, verify
from oracle import Oracle
from study import run_study
from extended import run_extended
from packed_oracle import shortest_lengths
from representatives import schedule
from structure import cycle_bound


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


def solve(doc, check_distance=False):
    names, goal = parse(doc)
    width = len(names)
    if check_distance and width > 6:
        raise ValueError("integer BFS supports at most six real locations")
    changed, pure = cycle_bound(goal)
    bound = changed + len(pure)
    plans = {"snapshot": snapshot(goal), "greedy": greedy(goal), "representative": schedule(goal)}
    if len(plans["representative"]) != bound:
        raise ValueError("representative schedule disagrees with the graph bound")
    integer_distance = shortest_lengths(width)[0][goal] if check_distance else None
    if integer_distance is not None and integer_distance != bound:
        raise ValueError("integer BFS disagrees with the graph bound")
    if len(names) <= 4:
        plans["bfs_one_slot"] = Oracle(len(names)).witness(goal)
        plans["bfs_zero_slots"] = Oracle(len(names), 0).witness(goal)
    schedules = {k: None if v is None else describe(names, goal, v) for k, v in plans.items()}
    return {"registers": names, "parallel_result": [names[i] for i in goal],
            "exact_search": len(names) <= 4, "schedules": schedules,
            "structural_bound": {"changed": changed, "pure_cycles": [[names[i] for i in cycle] for cycle in pure],
                                 "moves": bound}, "integer_bfs_distance": integer_distance}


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
    bound = report["structural_bound"]
    plans = report["schedules"]
    print(f"\nGraph bound    {bound['changed']} changed + {len(bound['pure_cycles'])} pure cycles = {bound['moves']} mov")
    print(f"Greedy gap     {plans['greedy']['moves'] - bound['moves']} mov")
    if report["integer_bfs_distance"] is not None:
        print(f"Integer BFS    {report['integer_bfs_distance']} mov (one scratch slot available)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("solve", help="trace one parallel assignment")
    inspect.add_argument("edge", type=Path, help="edge JSON path")
    inspect.add_argument("--json", action="store_true", help="emit machine-readable traces")
    inspect.add_argument("--distance", action="store_true", help="also check the length by integer BFS (1..6 registers)")
    study = commands.add_parser("study", help="regenerate raw results for all 288 targets")
    study.add_argument("--out", type=Path, required=True)
    extended = commands.add_parser("audit", help="check the representative schedule and graph bound with integer BFS")
    extended.add_argument("--out", type=Path, required=True)
    extended.add_argument("--max-registers", type=int, choices=range(1, 7), default=6)
    args = parser.parse_args()
    try:
        if args.command == "study":
            summary = run_study(args.out)
            print(f"Checked {sum(row['totals']['cases'] for row in summary)} parallel assignments in {args.out}")
        elif args.command == "audit":
            summary = run_extended(args.out, args.max_registers)
            for row in summary:
                print(f"n={row['n']}: {row['cases']} targets verified; greedy gaps {row['greedy_gap_counts']}")
        else:
            doc = json.loads(args.edge.read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_keys)
            report = solve(doc, args.distance)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                render(report)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"copyfloor: {exc}\n")


if __name__ == "__main__":
    main()
