"""Command-line entry point for MRO Loom."""
import argparse
import json
import sys

from loom import InputError, analyze, compare, read_graph


def read_file(path):
    if path == "-":
        return read_graph(sys.stdin)
    with open(path, encoding="utf-8") as stream:
        return read_graph(stream)


def blocked_line(block):
    reasons = ", ".join(f"{w['row']} requires {w['before']} first" for w in block["by"])
    return f"{block['head']} blocked: {reasons}"


def describe(report):
    traces = list(report.get("ancestor_traces", []))
    if "trace" in report:
        traces.append(report["trace"])
    for trace in traces:
        print("Merge", trace["class"])
        for label, values in trace["rows"].items():
            print(" ", label, "=", " > ".join(values))
        for step in trace["steps"]:
            for block in step["blocked"]:
                print("   ", blocked_line(block))
            print("  take", step["take"], "from", ", ".join(step["consumed"]))
    if report["ok"]:
        print("MRO", " > ".join(report["order"]))
        if "method" in report:
            print(f"{report['method']} owner", report["owner"] or "(undeclared)")
            print("  declaration chain", " > ".join(report["providers"]) or "(empty)")
        return
    print(f"{report['target']} failed at {report['at']} ({report['kind']})")
    if "path" in report:
        print("  path", " > ".join(report["path"]))
    if "base" in report:
        print("  base", report["base"])
    if "prefix" in report:
        print("  prefix", " > ".join(report["prefix"]))
        for label, row in report["remaining"].items():
            print(" ", label, "=", " > ".join(row))
        cycle = report["precedence_cycle"]
        print("  precedence loop", " < ".join([cycle[0]["before"]] + [edge["after"] for edge in cycle]))
        for block in report["blocked"]:
            print(" ", blocked_line(block))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explain C3 inheritance and declared method lookup.")
    subs = parser.add_subparsers(dest="command", required=True)
    for command in ("inspect", "diff"):
        sub = subs.add_parser(command)
        sub.add_argument("file", help="class graph JSON or - for stdin")
        if command == "diff":
            sub.add_argument("after", help="second class graph JSON")
        sub.add_argument("target", help="class to resolve")
        sub.add_argument("--method", help="declared method name")
        sub.add_argument("--json", action="store_true", help="produce structured JSON")
        if command == "inspect":
            sub.add_argument("--all-merges", action="store_true", help="also explain each reachable ancestor")
            sub.add_argument("--trace", action="store_true", help="show each merge choice for the target or failing ancestor")
    args = parser.parse_args(argv)
    try:
        if args.command == "diff" and args.file == args.after == "-":
            raise InputError("only one diff input may use stdin")
        first = analyze(read_file(args.file), args.target, args.method, getattr(args, "trace", False),
                        getattr(args, "all_merges", False))
        if args.command == "diff":
            second = analyze(read_file(args.after), args.target, args.method)
            result = compare(first, second)
        else:
            result = first
    except (OSError, ValueError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.command == "inspect":
        describe(first)
    else:
        print("Before")
        describe(first)
        print("After")
        describe(second)
        print("Lookup result", "unchanged" if result["same"] else "changed")
        for move in result.get("moved", []):
            print(f"  {move['class']}: position {move['from'] + 1} -> {move['to'] + 1}")
        for key in ("removed", "added"):
            if result.get(key):
                print(" ", key, ", ".join(result[key]))
    return 0 if first["ok"] and (args.command != "diff" or second["ok"]) else 1


if __name__ == "__main__":
    sys.exit(main())
