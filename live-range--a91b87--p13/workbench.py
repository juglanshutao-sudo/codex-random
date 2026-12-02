"""Inspect CFG register allocation, validate a saved certificate, or run a program."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from allocate import analyze
from ir import parse
from machine import execute, lower, source_machine
from verifier import check


def compile_program(blocks, k, spill_costs=None):
    report = analyze(blocks, k, spill_costs)
    report["machine"] = lower(blocks, report["homes"])
    check(blocks, report, k)
    return report


def format_names(names):
    return "{" + ", ".join(names) + "}"


def render(report):
    print(f"K={report['registers']}  peak live={report['peak_live']}  stack slots={report['spill_slots']}")
    print("Fixed-point sweeps: " + " -> ".join(", ".join(x) or "stable" for x in report["iterations"]))
    for b, view in report["blocks"].items():
        print(f"\n{b} -> {', '.join(view['successors']) or 'return'}"
              f"   IN {format_names(view['in'])}   OUT {format_names(view['out'])}")
        print(f"  USE {format_names(view['use'])}   DEF {format_names(view['def'])}")
        for row, bundle in zip(view["instructions"], report["machine"][b]):
            print(f"  {row['line']:>3}  {row['instruction']:<24} "
                  f"{format_names(row['before'])} -> {format_names(row['after'])}")
            print("       " + " | ".join(" ".join(tokens) for tokens in bundle))
    print("\nInterference (one witness per edge)")
    for e in report["edges"]:
        print(f"  {e['pair'][0]} -- {e['pair'][1]}   L{e['line']} {e['reason']}")
    print("Simplification order (asterisk = potential spill): "
          + " ".join(s["variable"] + ("*" if s["optimistic"] else "") for s in report["simplify"]))
    print("Homes: " + ", ".join(f"{v}={loc}" for v, loc in report["homes"].items()))


def check_execution(blocks, report, args, limit, reference):
    result = execute(blocks, report["machine"], args, limit)
    if any(result[key] != reference[key] for key in ("value", "steps")):
        raise ValueError("source and allocated execution disagree")
    return result


def compare(blocks, budgets, args, profile_args, limit):
    if not budgets or any(type(k) is not int or k < 1 for k in budgets):
        raise ValueError("register budgets must be positive integers")
    source = source_machine(blocks)
    visits = Counter()
    profile = execute(blocks, source, profile_args, limit, visits)
    reference = execute(blocks, source, args, limit)
    costs = Counter()
    for b, code in blocks.items():
        for j, inst in enumerate(code):
            for v in set(inst.uses):
                costs[v] += visits[b, j]
            if inst.dest:
                costs[inst.dest] += visits[b, j]
    rows = []
    for k in sorted(set(budgets)):
        for strategy, weights in (("degree", None), ("profile", costs)):
            report = compile_program(blocks, k, weights)
            machine = report["machine"]
            statics = Counter(op[0] for code in machine.values() for bundle in code for op in bundle)
            result = check_execution(blocks, report, args, limit, reference)
            rows.append({"k": k, "strategy": strategy, "peak_live": report["peak_live"],
                         "spilled": [v for v, home in report["homes"].items() if home.startswith("s")],
                         "static_loads": statics["load"], "static_stores": statics["store"],
                         "executed_loads": result["load"], "executed_stores": result["store"]})
    return {"profile_args": profile_args, "profile_steps": profile["steps"], "args": args,
            "value": reference["value"], "steps": reference["steps"],
            "profile_accesses_if_spilled": dict(sorted(costs.items())), "rows": rows}


def render_comparison(table):
    print(f"Profile args={table['profile_args']} ({table['profile_steps']} steps); "
          f"evaluated args={table['args']} return {table['value']} in {table['steps']} steps")
    print("Sampled load/store cost per spilled name: " + ", ".join(
        f"{v}={cost}" for v, cost in table["profile_accesses_if_spilled"].items()))
    print(" K  strategy  peak   static L/S   executed L/S   spilled variables")
    for r in table["rows"]:
        static = f"{r['static_loads']}/{r['static_stores']}"
        dynamic = f"{r['executed_loads']}/{r['executed_stores']}"
        print(f"{r['k']:2}  {r['strategy']:<8}  {r['peak_live']:>4}   {static:>10}   {dynamic:>12}   "
              + (", ".join(r["spilled"]) or "none"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("analyze", "verify", "run", "compare"):
        p = sub.add_parser(name)
        p.add_argument("source", help="UTF-8 IR file, or - for stdin")
        if name == "compare":
            p.add_argument("-k", "--registers", type=int, nargs="+", required=True, help="budgets to compare")
            p.add_argument("--profile-args", nargs="*", type=int, help="training input (defaults to --args)")
        else:
            p.add_argument("-k", "--registers", type=int, required=True, help="persistent register budget")
        if name in {"analyze", "compare"}:
            p.add_argument("--format", choices=["text", "json"], default="text")
        elif name == "verify":
            p.add_argument("certificate", type=Path)
        if name in {"run", "compare"}:
            p.add_argument("--args", nargs="*", type=int, default=[])
            p.add_argument("--max-steps", type=int, default=10000)
    args = parser.parse_args()
    try:
        if args.action != "compare" and args.registers < 1:
            raise ValueError("register budget must be positive")
        source = sys.stdin.read() if args.source == "-" else Path(args.source).read_text(encoding="utf8")
        blocks = parse(source)
        if args.action == "compare":
            train = args.args if args.profile_args is None else args.profile_args
            table = compare(blocks, args.registers, args.args, train, args.max_steps)
            if args.format == "json":
                print(json.dumps(table, indent=2))
            else:
                render_comparison(table)
            return
        if args.action == "verify":
            report = json.loads(args.certificate.read_text(encoding="utf8"))
            count = check(blocks, report, args.registers)
            print(f"Verified {count} instructions and {len(report['edges'])} interference edges at K={args.registers}.")
            return
        report = compile_program(blocks, args.registers)
        if args.action == "analyze":
            if args.format == "json":
                print(json.dumps(report, indent=2))
            else:
                render(report)
        else:
            source_result = execute(blocks, source_machine(blocks), args.args, args.max_steps)
            result = check_execution(blocks, report, args.args, args.max_steps, source_result)
            print(json.dumps({"source": source_result, "allocated": result}, indent=2))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
