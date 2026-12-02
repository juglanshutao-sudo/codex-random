#!/usr/bin/env python3
"""Phase Watch • audit phase coverage for a target with a known ephemeris."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from chart import chart
from extended import fmt, number, read_report
from phase_math import fold, largest_arcs, next_window, one_more


def analyze(args):
    epoch = number(args.epoch, "epoch")
    period = number(args.period, "period")
    if period <= 0:
        raise ValueError("period must be positive")
    bands = list(dict.fromkeys(item.strip().upper() for item in args.bands.split(","))) if args.bands else []
    if any(not b.isascii() or not b.replace("_","").replace("-","").isalnum() or len(b)>12 for b in bands):
        raise ValueError("bands must be comma-separated filter codes")
    path = Path(args.input)
    payload = path.read_bytes()
    rows, bands = read_report(payload, args.target, bands, args.basis)
    after = number(args.after, "after") if args.after is not None else max(row.time for row in rows)
    groups = defaultdict(list)
    folded = []
    for row in rows:
        cycle, phase = fold(row.time, epoch, period)
        groups[row.band].append((row,cycle,phase))
        folded.append([row.line,row.band,row.observer,row.raw_date,row.date_type,fmt(row.time,18),cycle,fmt(phase),
                       str(phase),"fainter_than" if row.limit else "detection",fmt(row.magnitude,18),
                       fmt(row.error,18) if row.error is not None else "na",row.transform,row.mtype])
    report = {"schema_version":1,"input_file":path.name,"input_sha256":hashlib.sha256(payload).hexdigest(),
              "target":args.target,"basis":args.basis,"epoch":args.epoch,"period_days":args.period,
              "after":fmt(after,18),"selected_measurements":len(rows),"filters":{}}
    arcmap = {}
    for band in bands:
        band_rows = groups[band]
        detections = [(r,p) for r,_,p in band_rows if not r.limit]
        lines_at = defaultdict(list)
        for row,phase in detections:
            lines_at[phase].append(row.line)
        arcs = largest_arcs(lines_at)
        arcmap[band] = arcs
        winners = []
        for arc in arcs:
            start, available, end = next_window(arc,epoch,period,after)
            winners.append(dict(start_phase=fmt(arc.start),end_phase=fmt(arc.end),width_phase=fmt(arc.width),
                                width_exact=str(arc.width),width_days=fmt(arc.width*period),wraps=arc.wraps,
                                start_lines=lines_at[arc.start],end_lines=lines_at[arc.end],
                                next_window=dict(start=fmt(start,18),available_from=fmt(available,18),end=fmt(end,18))))
        report["filters"][band]=dict(detections=len(detections),fainter_than=len(band_rows)-len(detections),
                                     distinct_phases=len(lines_at),status="measured" if arcs else "no_detections",
                                     widest_arcs=winners)
        if getattr(args, "plan_one", False):
            options = []
            for midpoint, remaining in one_more(lines_at):
                instant = epoch + midpoint * period
                instant += -((instant - after) // period) * period
                options.append(dict(phase_exact=str(midpoint), next_date=fmt(instant,18),
                                    remaining_phase_exact=str(remaining),
                                    remaining_minutes=fmt(remaining * period * 1440)))
            report["filters"][band]["one_extra_detection"] = options
    return report, folded, chart(args.target,args.basis,args.epoch,args.period,bands,groups,arcmap)


def write_bundle(report, folded, svg, dest):
    if dest.exists():
        raise ValueError(f"output already exists: {dest}; choose a new directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".phase-",dir=dest.parent))
    try:
        (stage/"coverage.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        with (stage/"observations.tsv").open("w",newline="",encoding="utf-8") as handle:
            writer = csv.writer(handle,delimiter="\t",lineterminator="\n")
            writer.writerow(["line","band","observer","source_date","source_date_type","time","cycle","phase",
                             "phase_exact","kind","magnitude_or_limit","mag_error","trans","mtype"])
            writer.writerows(folded)
        (stage/"phase.svg").write_text(svg,encoding="utf-8")
        os.rename(stage,dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", help="local AAVSO Extended photometry, UTF-8")
    cli.add_argument("--target",required=True,help="exact identifier (case insensitive)")
    cli.add_argument("--epoch",required=True,help="phase zero in the declared basis")
    cli.add_argument("--period",required=True,help="known positive period in days")
    cli.add_argument("--basis",required=True,choices=["JD","HJD"],help="shared basis of epoch and planning dates")
    cli.add_argument("--after",help="date from which to project; default latest selected measurement")
    cli.add_argument("--bands",help="comma-separated filter codes; default all for target")
    cli.add_argument("--plan-one", action="store_true", help="project a single extra detection per filter at a widest-gap midpoint")
    cli.add_argument("--out",required=True,type=Path,help="new output directory")
    args=cli.parse_args()
    try:
        report, folded, svg=analyze(args)
        write_bundle(report,folded,svg,args.out)
    except (ValueError,OSError) as ex:
        cli.exit(2,f"phase-watch: {ex}\n")
    print(f"{args.target}: {len(folded)} measurements · {len(report['filters'])} bands → {args.out}")
    for band, data in report["filters"].items():
        for arc in data["widest_arcs"]:
            window=arc["next_window"]
            print(f"{band}: {arc['start_phase']} → {arc['end_phase']} ({arc['width_days']} d); {args.basis} {window['available_from']} to {window['end']}")
        if not data["widest_arcs"]:
            print(f"{band}: no detections ({data['fainter_than']} limits)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
