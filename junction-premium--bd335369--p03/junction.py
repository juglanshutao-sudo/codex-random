#!/usr/bin/env python3
"""Compare certificates for pricing shared junctions. Standard library only."""
import argparse
import json
from pathlib import Path

from experiment import draw_trees, dump, run, write_ledger
from steiner import Graph, family, solve
from verification import validate, verify_witness
from supplements import bound_study, sensitivity


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    gs = sub.add_parser("solve", help="read a connected graph in JSON")
    gs.add_argument("graph", type=Path)
    fs = sub.add_parser("family", help="generate a complete terminal graph and a shared hub")
    for name, value in [("k",5),("h",4),("d",7),("delta",0),("seed",0)]:
        fs.add_argument("--"+name,type=int,default=value)
    for cmd in (gs, fs):
        cmd.add_argument("--ties", choices=("first","few","many"), default=None)
        cmd.add_argument("--svg", type=Path, help="export an annotated edge diagram")
        cmd.add_argument("--ledger", type=Path, help="export per-edge billing CSV")
        cmd.add_argument("--save", type=Path, help="save graph, tie policy and result as JSON")
    scan = sub.add_parser("scan", help="run the 66 symmetric and 64 perturbed cases")
    scan.add_argument("--out", type=Path, required=True)
    sens = sub.add_parser("sensitivity", help="compare all tie policies on each of the 64 seeded graphs")
    sens.add_argument("--out", type=Path, required=True)
    bounds = sub.add_parser("bounds", help="compare measured ratios with the leaf-count guarantee")
    bounds.add_argument("--out", type=Path, required=True)
    replay = sub.add_parser("check", help="recompute a saved solution and verify its original-graph certificate")
    replay.add_argument("graph", type=Path)
    replay.add_argument("--oracle", action="store_true", help="also enumerate at most 12 optional nodes")
    sub.add_parser("verify", help="run independent small-graph oracles and controls")
    args = p.parse_args()
    try:
        if args.command == "verify":
            answer = validate()
        elif args.command == "bounds":
            answer = bound_study(args.out)
        elif args.command == "check":
            answer = verify_witness(json.loads(args.graph.read_text(encoding="utf-8")), args.oracle)
        elif args.command == "sensitivity":
            answer = sensitivity(args.out)
        elif args.command == "scan":
            summary = run(args.out)
            answer = {k:v for k,v in summary.items() if k != "primary"}
        else:
            if args.command == "solve":
                obj = json.loads(args.graph.read_text(encoding="utf-8"))
                g = Graph.read(obj)
                ties = args.ties or obj.get("tie_rule", "first")
                if ties not in ("first","few","many"):
                    raise ValueError("unknown tie_rule")
            else:
                g = family(args.k,args.h,args.d,args.delta,args.seed)
                ties = args.ties or "first"
            answer = solve(g, ties)
            if args.save:
                dump(args.save, {**g.data(), "tie_rule": ties, "solution": answer})
            if args.ledger:
                write_ledger(args.ledger, g, answer)
            if args.svg:
                draw_trees(args.svg, g, answer)
        print(json.dumps(answer, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        p.exit(2, f"junction: {error}\n")


if __name__ == "__main__":
    main()
