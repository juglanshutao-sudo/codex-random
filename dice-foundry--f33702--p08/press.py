#!/usr/bin/env python3
"""Solve a stock brief or reopen a face design and produce an offline table kit."""
import argparse
import csv
import json
from pathlib import Path
import sys
import tempfile

from foundry import audit, solve, tune
from printing import pdf_bytes, sheets


def read(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)


def write_json(path, obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=True)+"\n",encoding="utf-8")


def table(path, headers, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def emit(path, spec, faces):
    result = audit(spec, faces)
    write_json(path/"design.json",{"format":"dice-foundry/1","spec":spec,"faces":faces})
    write_json(path/"audit.json", result)
    matrix = result["matrix"]
    table(path/"matrix.csv",list(matrix[0]),(r.values() for r in matrix))
    names = list(spec["sizes"])
    table(path/"inventory.csv",["label","available","allocated",*(f"die/{n}" for n in names)],
          ([r["label"],r["available"],r["allocated"],*(r["by_die"][n] for n in names)] for r in result["inventory"]))
    table(path/"witness.csv",["left","right","left_face","right_face","left_value","right_value","outcome"],
          ((a,b,i,j,x,y,"win" if x>y else "loss" if x<y else "tie") for a in names for b in names
           for i,x in enumerate(faces[a],1) for j,y in enumerate(faces[b],1)))
    pages = sheets(spec,faces,result)
    for i,p in enumerate(pages,1):
        (path/f"sheet-{i}.svg").write_text(p.svg(),encoding="utf-8")
    (path/"table-kit.pdf").write_bytes(pdf_bytes(pages))
    return result["target_met"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd",required=True)
    for name, desc in [("solve","allocate the entire inventory to the requested graph"),
                       ("open","check an edited design and regenerate its print kit"),
                       ("tune","search all single cross-die exchanges for a stronger design")]:
        sub = subs.add_parser(name,help=desc)
        sub.add_argument("input",type=Path)
        sub.add_argument("output",type=Path,help="new directory for results")
        if name=="solve":
            sub.add_argument("--budget",type=int,default=100000,help="maximum candidate die allocations (default 100000)")
    args = parser.parse_args(argv)
    try:
        if args.output.exists() or args.output.is_symlink():
            raise ValueError("output already exists; choose a new directory")
        data = read(args.input)
        adjustment = None
        if args.cmd=="solve":
            spec = data
            result = solve(spec,args.budget)
            faces = result.get("faces")
        else:
            if not isinstance(data,dict) or set(data)!={"format","spec","faces"} or data["format"]!="dice-foundry/1":
                raise ValueError("open expects a dice-foundry/1 design.json")
            spec, faces = data["spec"], data["faces"]
            audit(spec,faces)
            result = None
            if args.cmd == "tune":
                faces, adjustment = tune(spec,faces)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".foundry-",dir=args.output.parent) as tmp:
            packet = Path(tmp)/"kit"
            packet.mkdir()
            if result is not None:
                write_json(packet/"search.json",{k:v for k,v in result.items() if k!="faces"})
            if adjustment is not None:
                write_json(packet/"swap.json",adjustment)
                print(f"{adjustment['considered']} possible value swaps | {adjustment['swap'] or 'already locally best'}")
            if faces is not None:
                met = emit(packet,spec,faces)
                summary = "all requested edges met" if met else "one or more requested edges missed"
                print(f"{len(faces)} dice | {summary}")
                code = 0 if met else 5
            else:
                code = 3 if result["status"]=="budget" else 4
            if result is not None:
                print(f"{result['status']} | {result['visited']} allocations | {result['pruned']} pruned")
            packet.rename(args.output)
        print(args.output)
        return code
    except (ValueError,OSError,RecursionError) as error:
        print(f"Dice Foundry: {error}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
