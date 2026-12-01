"""Inspect CFG register allocation, validate a saved certificate, or run a program."""
import argparse
import json
from pathlib import Path
import sys

from allocate import analyze
from ir import parse
from machine import execute, lower, source_machine
from verifier import check


def compile_program(blocks, k):
    report = analyze(blocks, k)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("analyze", "verify", "run"):
        p = sub.add_parser(name)
        p.add_argument("source", help="UTF-8 IR file, or - for stdin")
        p.add_argument("-k", "--registers", type=int, required=True, help="persistent register budget")
        if name == "analyze":
            p.add_argument("--format", choices=["text", "json"], default="text")
        elif name == "verify":
            p.add_argument("certificate", type=Path)
        else:
            p.add_argument("--args", nargs="*", type=int, default=[])
            p.add_argument("--max-steps", type=int, default=10000)
    args = parser.parse_args()
    try:
        if args.registers < 1:
            raise ValueError("register budget must be positive")
        source = sys.stdin.read() if args.source == "-" else Path(args.source).read_text(encoding="utf8")
        blocks = parse(source)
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
            result = execute(blocks, report["machine"], args.args, args.max_steps)
            if result["value"] != source_result["value"] or result["steps"] != source_result["steps"]:
                raise ValueError("source and allocated execution disagree")
            print(json.dumps({"source": source_result, "allocated": result}, indent=2))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
