"""Inspect symbolic Cholesky fill and reproduce the fixed graph experiment."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from experiment import run_numeric_study, run_study
from graphs import FAMILIES, LABELS, Graph, family, relabel
from numeric import compare_matrix
from oracle import exact
from symbolic import METHODS, eliminate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("study", help="write the complete deterministic experiment to stdout as TSV")
    commands.add_parser("numeric-study", help="measure 36 exact rational factorizations and write CSV")
    commands.add_parser("demo", help="print the two adversarial cases and exact small optima")
    trace = commands.add_parser("trace", help="inspect a built-in graph")
    trace.add_argument("family", choices=FAMILIES)
    trace.add_argument("size", type=int, help="tree height, clique block count, cycle length or grid side")
    trace.add_argument("--labels", choices=LABELS, default="canonical")
    analyze = commands.add_parser("analyze", help='read {"n": int, "edges": [[u,v],...]}')
    analyze.add_argument("file", type=Path)
    for p in (trace, analyze):
        p.add_argument("--method", choices=METHODS, default="dynamic")
        p.add_argument("--exact", action="store_true", help="include witnesses for each optimal objective (n <= 14)")
    numeric = commands.add_parser("numeric", help="compare structural and exact rational LDLᵀ counts")
    numeric.add_argument("file", type=Path, help="square symmetric positive definite integer matrix in JSON")
    numeric.add_argument("--method", choices=METHODS, default="natural")
    args = parser.parse_args()
    try:
        if args.command == "numeric-study":
            run_numeric_study(sys.stdout)
            return
        if args.command == "numeric":
            matrix = json.loads(args.file.read_text(encoding="utf-8"))
            print(json.dumps(compare_matrix(matrix, args.method), indent=2))
            return
        if args.command == "study":
            run_study(sys.stdout)
            return
        if args.command == "demo":
            print("case       method    fill   peak    nnz")
            for name, size in [("tree", 7), ("chain", 2)]:
                graph = family(name, size)
                for method in METHODS:
                    r = eliminate(graph, method)
                    print(f"{name}/{size:<4}  {method:<8} {r.fill:5d} {r.peak:6d} {r.nnz:6d}")
            print("chain/2 exact:", json.dumps(exact(family("chain", 2)), separators=(",", ":")))
            return
        if args.command == "trace":
            graph, ids = relabel(family(args.family, args.size), args.labels)
        else:
            data = json.loads(args.file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or set(data) != {"n", "edges"} or not isinstance(data["edges"], list):
                raise ValueError('expected an object with integer n and array edges')
            graph = Graph(data["n"], data["edges"])
            ids = list(range(graph.n))
        opt = exact(graph) if args.exact else None
        r = eliminate(graph, args.method)
        out = {"n": graph.n, "edges": graph.edges, "original_to_label": ids,
               "method": args.method, "result": asdict(r)}
        if opt is not None:
            out["exact"] = opt
        json.dump(out, sys.stdout, indent=2)
        print()
    except (OSError, ValueError) as exc:
        parser.exit(2, f"fillfront: {exc}\n")


if __name__ == "__main__":
    main()
