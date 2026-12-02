#!/usr/bin/env python3
"""Rank the influence of deleting each station in an ordered calibration series."""
import argparse
import csv
import json
from pathlib import Path
import sys
from calibration import calibrate, predict
from study import write_study
from influence import ranking, stations
from influence_study import publish


def read_observations(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != ["x","y"]:
            raise ValueError("expected CSV header x,y")
        for row in reader:
            try:
                if set(row) != {"x","y"}:
                    raise ValueError()
                yield float(row["x"]), float(row["y"])
            except (TypeError,ValueError) as exc:
                raise ValueError(f"invalid observation on line {reader.line_num}") from exc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    infl = sub.add_parser("influence",help="rank stations and compare exact vs local deletion refits")
    infl.add_argument("csv")
    selection = infl.add_mutually_exclusive_group()
    selection.add_argument("--summary",action="store_true",help="rank every station without the survivor matrix")
    selection.add_argument("--station",type=float,help="include full survivor details only for this coordinate")
    panel = sub.add_parser("panel",help="rebuild the registered station-influence study")
    panel.add_argument("directory")
    fit = sub.add_parser("fit",help="write calibration and optional query predictions as JSON")
    fit.add_argument("csv")
    fit.add_argument("--audit",action="store_true", help="include exact pooled-prefix constraint diagnostics")
    fit.add_argument("--at",type=float,nargs="+",default=[],metavar="X")
    exp = sub.add_parser("study",help="run the fixed experiment into a new directory")
    exp.add_argument("directory")
    args = p.parse_args()
    try:
        if args.command == "influence":
            result = ranking(stations(read_observations(args.csv)),args.station,summary_only=args.summary)
            print(json.dumps(result,allow_nan=False,indent=2))
            return
        if args.command == "panel":
            print(json.dumps(publish(args.directory)))
            return
        if args.command == "study":
            summary = write_study(args.directory)
            print(json.dumps({"directory":args.directory,"H1":summary["hypothesis_supported"]}))
            return
        audit = [] if args.audit else None
        levels, curves, blocks = calibrate(read_observations(args.csv), audit=audit)
        result = dict(protocol="plateau-ledger-fit/1",levels=levels,models=curves,
                      blocks=[dict(first=levels[b.start],last=levels[b.stop-1],samples=b.count,
                                   mean=b.mean) for b in blocks],
                      queries=[dict(x=x,clipped=x<levels[0] or x>levels[-1],
                                    **{m:predict(levels,y,x) for m,y in curves.items()}) for x in args.at])
        if audit is not None:
            result["pool_certificates"] = audit
        print(json.dumps(result,allow_nan=False,indent=2))
    except (ValueError,OverflowError,OSError,csv.Error) as exc:
        p.exit(2,f"ledger: {exc}\n")

if __name__ == "__main__":
    main()
