"""CLI for running or comparing global orders and reopening exported results."""
import argparse
import itertools
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from baseline import binary
from engine import execute, validate, variables
from planner import plan


def write_json(value, target):
    if target is None:
        json.dump(value, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return
    # Replace only after serialization finishes, so an interrupted write keeps
    # a previous successful export readable.
    temporary = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as out:
            temporary = Path(out.name)
            json.dump(value, out, ensure_ascii=False, indent=2)
            out.write("\n")
        os.replace(temporary, target)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def report(tables, order, trace, plan, seek_limit=0):
    result = execute(tables, order, trace, seek_limit)
    rows = result.pop("rows")
    output = {"relations": [{"name": "Join", "columns": order, "rows": rows}],
              "row_count": len(rows), **result}
    if plan:
        _, _, output["binary_stages"] = binary(tables, plan)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description="逐列会合 · 自然联接与访问计数")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="enumerate rows in the selected order")
    run.add_argument("--order", nargs="+", metavar="COLUMN")
    run.add_argument("--trace", type=int, default=32, metavar="N", help="retain first N matched prefixes")
    run.add_argument("--seek-trace", type=int, default=0, metavar="N", help="retain first N seek events")
    compare = commands.add_parser("compare", help="compare work across variable orders")
    compare.add_argument("--order", nargs="+", action="append", metavar="COLUMN",
                         help="repeat for each order; by default use every permutation (up to 6 variables)")
    planning = commands.add_parser("plan", help="minimize total proper intermediate rows for a left-deep plan")
    for p in (run, compare, planning):
        p.add_argument("input", type=Path)
        p.add_argument("--output", "-o", type=Path, help="write UTF-8 JSON")
    for command in (run, compare):
        command.add_argument("--binary-plan", nargs="+", metavar="TABLE", help="also materialize this binary plan")
    args = parser.parse_args(argv)
    try:
        if args.output and args.output.resolve() == args.input.resolve():
            raise ValueError("input and output paths must differ")
        tables = validate(json.loads(args.input.read_text(encoding="utf-8")))
        default = variables(tables)
        if args.command == "run":
            data = report(tables, args.order or default, args.trace, args.binary_plan, args.seek_trace)
        elif args.command == "plan":
            data = plan(tables)
        else:
            if not args.order and len(default) > 6:
                raise ValueError("over 6 variables: specify each comparison order with --order")
            orders = args.order or itertools.permutations(default)
            data = {"comparisons": []}
            for order in orders:
                measured = execute(tables, order, collect_rows=False)
                data["comparisons"].append({"order": order, "rows": measured["row_count"],
                                            "build": measured["build"], "levels": measured["levels"]})
            if args.binary_plan:
                _, _, data["binary_stages"] = binary(tables, args.binary_plan)
        write_json(data, args.output)
        return 0
    except (OSError, ValueError) as error:
        print(f"loom: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
