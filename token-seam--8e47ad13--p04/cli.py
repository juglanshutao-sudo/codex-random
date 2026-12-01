"""Align two UTF-8 text files, or apply a checked JSON edit script to a source."""
import argparse
import json
from pathlib import Path

from alignment import cost, full, hybrid, replay, seam


def tokens(path):
    return Path(path).read_text(encoding="utf-8").split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    align = actions.add_parser("align", help="print a two-column JSON edit script")
    align.add_argument("source")
    align.add_argument("target")
    align.add_argument("--method", choices=["full", "seam", "hybrid"], default="seam")
    align.add_argument("--leaf-cells", type=int, help="maximum full-table cells per hybrid leaf (default 256)")
    apply = actions.add_parser("replay", help="print the replayed target tokens as a JSON array")
    apply.add_argument("source")
    apply.add_argument("script")
    args = parser.parse_args()
    try:
        source = tokens(args.source)
        if args.action == "align":
            target = tokens(args.target)
            if args.leaf_cells is not None and args.method != "hybrid":
                raise ValueError("--leaf-cells requires --method hybrid")
            if args.method == "hybrid":
                budget = 256 if args.leaf_cells is None else args.leaf_cells
                path = hybrid(source, target, budget)
            else:
                engine = full if args.method == "full" else seam
                path = engine(source, target)
            if replay(source, path) != target:
                raise RuntimeError("internal replay mismatch")
            result = {"format": "token-seam/1", "method": args.method, "cost": cost(path), "columns": path}
            if args.method == "hybrid":
                result["leaf_cells"] = budget
        else:
            doc = json.loads(Path(args.script).read_text(encoding="utf-8"))
            if not isinstance(doc, dict) or doc.get("format") != "token-seam/1":
                raise ValueError("expected a token-seam/1 document")
            path = doc.get("columns")
            if not isinstance(path, list):
                raise ValueError("expected columns array")
            result = replay(source, path)
            if type(doc.get("cost")) is not int or doc["cost"] != cost(path):
                raise ValueError("declared cost disagrees with columns")
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"token-seam: {exc}\n")


if __name__ == "__main__":
    main()
