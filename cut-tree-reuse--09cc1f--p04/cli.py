"""Read an integer graph and emit cut values and explicit partitions."""
import argparse
import json
from pathlib import Path

from cuts import METHODS, audit, parse_case, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--method", choices=METHODS, default="all")
    parser.add_argument("--seed", default=20261202, type=int, help="seed for uniform single-witness draws")
    parser.add_argument("--audit", action="store_true", help="verify every cut in the result")
    args = parser.parse_args()
    try:
        graph, update, queries = parse_case(json.loads(args.case.read_text()))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    answers, stats = run(graph, update, queries, args.method, seed=args.seed)
    out = {"method": args.method, "stats": stats, "answers": []}
    if args.audit:
        out["verified_by"] = audit(graph, update, queries, answers)
    for pair, ans in zip(queries, answers):
        row = {"query": pair, "value": ans.value, "source": ans.source,
               "side": [i for i in graph if ans.side & (1 << i)]}
        if ans.edge is not None:
            row["tree_edge"] = ans.edge
        if ans.old is not None:
            row["old_value"] = ans.old
        out["answers"].append(row)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
