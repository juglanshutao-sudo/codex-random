"""Analyze a matrix over F_p, verify its witnesses, or reproduce the study."""
import argparse
import json
from pathlib import Path

from rank import analyze, verify
from study import run_study


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    inspect = sub.add_parser("analyze", help="input JSON with rows and ncols, output certificate")
    inspect.add_argument("file", type=Path)
    inspect.add_argument("--prime", required=True, type=int)
    check = sub.add_parser("verify", help="verify a self-contained JSON certificate")
    check.add_argument("file", type=Path)
    study = sub.add_parser("study", help="write the predeclared data and results")
    study.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "study":
            result = run_study(args.out)
            print(json.dumps({k: result[k] for k in ("H1", "H2", "control")}))
        elif args.action == "analyze":
            source = read(args.file)
            result = analyze(source["rows"], source["ncols"], args.prime)
            verify(result)
            print(json.dumps(result, indent=2))
        else:
            result = read(args.file)
            verify(result)
            print(f"verified: structural rank {result['structural_rank']}, "
                  f"field rank {result['field_rank']} over F_{result['prime']}")
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    run()
