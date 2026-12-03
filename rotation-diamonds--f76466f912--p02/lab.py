#!/usr/bin/env python3
"""A rotation lattice workbench. Run with --help for the input contract."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys

from engine import explore, intervene, replay, validate
from oracle import blockers, verify
from routes import connect, positions_to_moves, verify_route

EXAMPLE = Path(__file__).parent / "examples" / "diamond.json"


def checked(case):
    graph = explore(case)
    graph["oracle"] = verify(case, graph)
    return graph


def compare(original, changed, base, altered):
    removed = sorted(set(base["states"]) - set(altered["states"]))
    added = sorted(set(altered["states"]) - set(base["states"]))
    retained = set(base["rotations"]) & set(altered["rotations"])
    old_order = set(map(tuple, base["precedes"]))
    new_order = set(map(tuple, altered["precedes"]))
    return dict(old_paths=base["paths"], new_paths=altered["paths"],
                retained=sorted(retained),
                lost_rotations=sorted(set(base["rotations"])-retained),
                new_rotations=sorted(set(altered["rotations"])-retained),
                gained_order=sorted((a,b) for a,b in new_order-old_order if {a,b} <= retained),
                released_order=sorted((a,b) for a,b in old_order-new_order if {a,b} <= retained),
                removed={p:blockers(changed,tuple(map(int,p))) for p in removed},
                added={p:blockers(original,tuple(map(int,p))) for p in added})


def sweep(case):
    base = checked(case)
    n = len(case["left"])
    rows = []
    for side in ("left","right"):
        for person in range(n):
            for pos in range(n-1):
                altered = intervene(case,side,person,pos)
                graph = checked(altered)
                effect = compare(case,altered,base,graph)
                rows.append(dict(side=side,person=person,position=pos,oracle=graph["oracle"],**effect))
    return rows


def sample(seed, repeats):
    rng = random.Random(seed)
    summaries = {k: Counter() for k in ("independent","shared_left")}
    rows = []
    for trial in range(repeats):
        left = [rng.sample(range(4),4) for _ in range(4)]
        right = [rng.sample(range(4),4) for _ in range(4)]
        for design, prefs in (("independent",left),("shared_left",[left[0]]*4)):
            graph = checked(dict(left=prefs,right=right))
            record = dict(trial=trial,design=design,states=len(graph["states"]),
                          diamonds=len(graph["diamonds"]),paths=graph["paths"])
            rows.append(record)
            totals = summaries[design]
            totals["cases"] += 1
            totals["with_diamond"] += bool(record["diamonds"])
            totals["one_solution"] += record["states"] == 1
    return dict(n=4,seed=seed,repeats=repeats,summary=summaries,rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=EXAMPLE,help="JSON file with left and right lists (n=1..7)")
    sub = parser.add_subparsers(dest="command",required=True)
    sub.add_parser("graph",help="state, cover, rotation, precedence and path certificate")
    audit = sub.add_parser("verify", help="independently verify a saved graph JSON against --input")
    audit.add_argument("graph_file", type=Path)
    swap = sub.add_parser("swap",help="compare a one-person adjacent edit")
    swap.add_argument("side",choices=("left","right"))
    swap.add_argument("person",type=int)
    swap.add_argument("position",type=int)
    sub.add_parser("sweep",help="all single adjacent swaps of the input")
    walk = sub.add_parser("walk",help="replay ordered canonical rotation strings from the left optimum")
    walk.add_argument("rotation",nargs="*")
    link = sub.add_parser("connect", help="connect complete routes by legal adjacent swaps")
    link.add_argument("--from", dest="source", nargs="*", type=int, help="indices in graph.rotations")
    link.add_argument("--to", dest="target", nargs="*", type=int, help="indices in graph.rotations")
    check_link = sub.add_parser("verify-route", help="check a saved square sequence")
    check_link.add_argument("file", type=Path)
    experiment = sub.add_parser("sample",help="paired four-by-four simulation, independent of --input")
    experiment.add_argument("--seed",type=int,default=402)
    experiment.add_argument("--repeats",type=int,default=200)
    args = parser.parse_args()
    if args.command == "sample":
        if args.repeats < 1:
            parser.error("repeats must be positive")
        result = sample(args.seed,args.repeats)
    else:
        try:
            case = json.loads(args.input.read_text(encoding="utf-8"))
            if args.command == "verify":
                validate(case)
                saved = json.loads(args.graph_file.read_text(encoding="utf-8"))
                result = verify(case, saved)
            elif args.command == "sweep":
                result = sweep(case)
            else:
                graph = checked(case)
                result = graph
                if args.command == "swap":
                    altered = intervene(case,args.side,args.person,args.position)
                    changed = checked(altered)
                    result = dict(before=graph, after=changed, change=compare(case,altered,graph,changed))
                elif args.command == "connect":
                    source = positions_to_moves(graph, args.source)
                    target = positions_to_moves(graph, args.target, largest=True)
                    result = connect(graph, source, target)
                elif args.command == "verify-route":
                    certificate = json.loads(args.file.read_text(encoding="utf-8"))
                    result = verify_route(graph, certificate)
                elif args.command == "walk":
                    result = dict(trace=replay(graph,args.rotation))
        except (ValueError, OSError, RuntimeError) as error:
            parser.error(str(error))
    json.dump(result,sys.stdout,ensure_ascii=False,indent=2)
    print()


if __name__ == "__main__":
    main()
