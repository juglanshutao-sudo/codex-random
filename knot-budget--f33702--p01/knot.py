"""Command-line analysis of time,value observations, using rational arithmetic."""
import argparse
import csv
import json
import sys
from fractions import Fraction

from core import frontier, greedy, optimal, segment_witness


def read_trace(handle):
    reader = csv.reader(handle, strict=True)
    if next(reader, None) != ["time", "value"]:
        raise ValueError("expected CSV header time,value")
    points, rows = [], []
    for fields in reader:
        row = reader.line_num
        if not fields:
            continue
        if len(fields) != 2:
            raise ValueError(f"row {row}: expected two fields")
        try:
            time, value = (Fraction(field.strip()) for field in fields)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"row {row}: expected finite rational time and value") from exc
        if points and time <= points[-1][0]:
            raise ValueError(f"row {row}: time must be strictly increasing")
        points.append((time, value))
        rows.append(row)
    if not points:
        raise ValueError("supply at least one observation")
    return points, rows


def describe(points, rows, knots):
    def observation(i):
        time, value = points[i]
        return {"index": i, "source_row": rows[i], "time": str(time), "value": str(value)}

    segments = tuple(zip(knots, knots[1:])) or ((0, 0),)
    left, right = segments[0]
    worst = segment_witness(points, left, right)
    worst_span = (left, right)
    for left, right in segments[1:]:
        candidate = segment_witness(points, left, right)
        if candidate[0] > worst[0]:
            worst = candidate
            worst_span = (left, right)
    error, pos, fitted = worst
    return {
        "segments": len(knots) - 1,
        "knots": [observation(i) for i in knots],
        "max_error": str(error),
        "witness": {**observation(pos), "fitted": str(fitted),
                    "segment_indices": list(worst_span)},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("fit", help="minimize segments under an error bound")
    fit.add_argument("csv", help="UTF-8 time,value CSV, or - for stdin")
    fit.add_argument("--epsilon", required=True, help="nonnegative maximum absolute error")
    fit.add_argument("--method", choices=("both", "greedy", "optimal"), default="both")
    curve = commands.add_parser("frontier", help="minimize error for each at-most knot budget")
    curve.add_argument("csv", help="UTF-8 time,value CSV, or - for stdin")
    curve.add_argument("--max-knots", type=int, required=True, help="inclusive knot budget")
    args = parser.parse_args(argv)
    try:
        if args.csv == "-":
            points, rows = read_trace(sys.stdin)
        else:
            with open(args.csv, newline="", encoding="utf-8-sig") as handle:
                points, rows = read_trace(handle)
        n = len(points)
        result = {"samples": n}
        if args.command == "fit":
            epsilon = Fraction(args.epsilon)
            if epsilon < 0:
                raise ValueError("epsilon must be nonnegative")
            result.update(epsilon=str(epsilon), solutions={})
            for name, solve in (("greedy", greedy), ("optimal", optimal)):
                if args.method in ("both", name):
                    result["solutions"][name] = describe(points, rows, solve(points, epsilon))
        else:
            least = min(2, n)
            if not least <= args.max_knots <= n:
                raise ValueError(f"max-knots must be in [{least}, {n}]")
            result["curve"] = [
                {"budget": budget, **describe(points, rows, knots)}
                for budget, knots in enumerate(frontier(points, args.max_knots), least)
            ]
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, ZeroDivisionError, OSError, csv.Error) as exc:
        parser.exit(2, f"knot: {exc}\n")


if __name__ == "__main__":
    main()
