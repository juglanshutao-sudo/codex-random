"""Stencil Ledger CLI."""
import argparse
import json
import re

from stencil import inspect


def main():
    p = argparse.ArgumentParser(description="First-derivative estimates for nonuniform samples")
    cmds = p.add_subparsers(dest="command", required=True)
    sample = cmds.add_parser("inspect", help="inspect a single measured stencil")
    # argparse's default option detector recognizes -0.2 but treats -2e-3 as a flag.
    sample._negative_number_matcher = re.compile(
        r"^-(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[eE][+-]?[0-9]+)?$"
    )
    sample.add_argument("--target", type=float, required=True)
    for name in ("nodes","values"):
        sample.add_argument("--"+name, nargs="+", type=float, required=True)
    sample.add_argument("--epsilon", type=float, default=0.0, help="uniform absolute error bound on each value")
    suite = cmds.add_parser("study", help="run the registered experiment")
    suite.add_argument("--out", required=True)
    args = p.parse_args()
    try:
        if args.command == "study":
            from experiment import run
            result = run(args.out)
        else:
            result = inspect(args.nodes, args.target, args.values, args.epsilon)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, ArithmeticError, OSError) as exc:
        p.exit(2, f"skew: {exc}\n")


if __name__ == "__main__":
    main()
