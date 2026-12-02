"""控制流铸印 · convert, inspect, verify and run CFGs."""
import argparse
import json
import sys

from compiler import analyze, build, verify
from ir import cycle_regions, read, require
from runtime import mutable_run, ssa_run
from lowering import lower


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("compile", "emit pruned SSA JSON"), ("analyze", "show dominators, frontiers and liveness"),
                            ("cycles", "list cyclic SCCs and their entry edges"),
                            ("lower", "turn verified SSA into a mutable CFG without phi nodes"),
                            ("lower-plan", "inspect edge copy placement and scheduling"),
                            ("lower-check", "compare SSA with its lowered mutable execution"),
                            ("verify", "verify a saved SSA file"), ("compare", "compile and compare both executions"),
                            ("run-ssa", "verify and interpret a saved SSA file")]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("file")
        if name in ("compare", "run-ssa", "lower-check"):
            cmd.add_argument("values", type=int, nargs="*", help="integer parameters in declaration order")
            cmd.add_argument("--fuel", type=int, default=10000, help="maximum block visits per engine")
            cmd.add_argument("--trace", action="store_true", help="emit block path and selected phi inputs")
    args = parser.parse_args(argv)
    try:
        p = read(args.file)
        if args.command == "compile":
            result = build(p)
        elif args.command == "analyze":
            result = analyze(p)
        elif args.command == "cycles":
            result = cycle_regions(p)
        elif args.command in ("lower", "lower-plan"):
            lowered, plan = lower(p)
            result = lowered if args.command == "lower" else plan
        elif args.command == "lower-check":
            lowered, plan = lower(p)
            expected, old_path = ssa_run(p, args.values, args.fuel)
            # A split edge adds at most one visit per original transfer.
            value, new_path = mutable_run(lowered, args.values, 2 * args.fuel)
            split = {step["block"] for step in plan if step["placement"] == "split_edge"}
            projected = [label for label in new_path if label not in split]
            require((expected, old_path) == (value, projected), "lowered CFG differs from SSA")
            result = {"ssa_return": expected, "mutable_return": value, "same_original_path": True,
                      "ssa_visits": len(old_path), "lowered_visits": len(new_path),
                      "split_edges": len(split)}
            if args.trace:
                result.update({"ssa_path": old_path, "lowered_path": new_path})
        elif args.command == "verify":
            result = verify(p)
        else:
            compiled = build(p) if args.command == "compare" else p
            verify(compiled)
            history = [] if args.trace else None
            value, path = ssa_run(compiled, args.values, args.fuel, history)
            result = {"ssa_return": value, "visits": len(path)}
            if args.command == "compare":
                source_value, source_path = mutable_run(p, args.values, args.fuel)
                require((value, path) == (source_value, source_path), "source and SSA executions disagree")
                result.update({"source_return": source_value, "same_path": True})
            if args.trace:
                result.update({"path": path, "phi_selections": history})
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        print(f"forge: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
