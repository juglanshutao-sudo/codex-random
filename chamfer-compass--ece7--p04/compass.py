"""Run a registered experiment or inspect a custom rectangular source field."""
import argparse
import json

from study import evaluate, write_study


def coordinate(text):
    try:
        x, y = text.split(",")
        return int(x), int(y)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use integer coordinates X,Y") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    batch = commands.add_parser("study", help="write all four geometries, pixel data and summaries")
    batch.add_argument("--sizes", type=int, nargs="+", default=[33, 65, 129])
    batch.add_argument("--out", required=True, help="new directory for experiment results")
    field = commands.add_parser("field", help="evaluate all masks on a custom field (JSON)")
    field.add_argument("--width", type=int, required=True)
    field.add_argument("--height", type=int, required=True)
    field.add_argument("--source", action="append", type=coordinate, required=True, metavar="X,Y")
    args = parser.parse_args()
    try:
        if args.command == "study":
            rows = write_study(args.sizes, args.out)
            print(f"Saved {len(rows)} comparisons in {args.out}")
        else:
            rows = evaluate(args.width, args.height, args.source)
            print(json.dumps(rows, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
