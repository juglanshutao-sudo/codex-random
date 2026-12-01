"""控制流铸印 · convert, inspect, verify and run CFGs."""
import argparse
import json
import sys

from compiler import analyze, build, verify
from ir import Diagnostic, read, require
from runtime import mutable_run, ssa_run


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("compile", "emit pruned SSA JSON"), ("analyze", "show dominators, frontiers and liveness"),
                            ("verify", "verify a saved SSA file"), ("compare", "compile and compare both executions"),
                            ("run-ssa", "verify and interpret a saved SSA file")]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("file")
        if name in ("compare", "run-ssa"):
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
