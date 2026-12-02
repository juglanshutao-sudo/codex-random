"""Select profitable fixed bookings under directed changeover times."""
import argparse
import json
from pathlib import Path

from cases import family, random_case
from schedule import load_case, solve
from study import case_data, experiment


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    read = commands.add_parser("solve", help="read a case JSON and output a comparison")
    read.add_argument("input", type=Path)
    read.add_argument("--trace", action="store_true", help="emit per-color queries and insertion decisions")
    read.add_argument("--tie-limit", type=int, help="audit up to this many tied optimal proposals and emit outcome witnesses")
    group = commands.add_parser("case", help="print a reproducible input case")
    group.add_argument("family", choices=["premium", "singleton", "bridge", "random"])
    group.add_argument("--slots", type=int, default=8)
    group.add_argument("--base", type=int, default=8)
    group.add_argument("--seed", type=int, default=0)
    group.add_argument("--density", choices=["dense", "sparse"], default="dense")
    group.add_argument("--scale", type=int, default=1)
    exp = commands.add_parser("study", help="write tables and witnesses into an empty directory")
    exp.add_argument("output", type=Path)
    args = p.parse_args()
    try:
        if args.command == "study":
            n, f, w = experiment(args.output)
            print(f"{n} paired cases, {f} family cases and {w} work comparisons saved in {args.output}")
            return
        if args.command == "case":
            if args.scale < 0:
                raise ValueError("setup scale must be nonnegative")
            if args.family == "random":
                jobs, matrix = random_case(args.seed, horizon=48 if args.density == "dense" else 144,
                                           scale=args.scale)
            else:
                jobs, matrix = family(args.family, args.slots, args.base)
            result = case_data(jobs, matrix)
        else:
            jobs, matrix = load_case(json.loads(args.input.read_text(encoding="utf-8")))
            result = solve(jobs, matrix, args.trace)
            if args.tie_limit is not None:
                from tieaudit import audit
                result["tie_audit"] = audit(jobs, matrix, args.tie_limit)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as error:
        p.exit(2, f"changeover: {error}\n")


if __name__ == "__main__":
    main()
