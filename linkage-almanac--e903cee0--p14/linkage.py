#!/usr/bin/env python3
"""Sweep a planar four-bar assembly and export a position ledger and coupler trace."""
import argparse
from collections import Counter
import csv
from html import escape
from itertools import groupby
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mechanism import read_job, solve


def summarize(model, rows, floor=0.):
    valid = [r for r in rows if r["px"] is not None]
    weakest = min(valid,key=lambda r:r["transmission_deg"],default=None)
    limits = []
    for alpha, kind in model.events:
        angles = [alpha] if alpha in (0,180) else [alpha,360-alpha]
        limits.extend({"angle_deg":a, "geometry":kind,
                       "continuation_switch":alpha in model.change_points} for a in angles)
    return {"name":model.name, "unit":model.unit, "branch":model.branch,
            "geometry":{k:getattr(model,k) for k in ("ground","crank","coupler","rocker","point")},
            "samples":len(rows), "counts":dict(Counter(r["status"] for r in rows)),
            "operating_windows":{"min_acute_transmission_deg":floor,
                                 "intervals_one_turn":model.operating_windows(floor)},
            "segments":max((r["segment"] for r in valid), default=0),
            "limits_one_turn":sorted(limits,key=lambda r:r["angle_deg"]),
            "minimum_sampled_transmission":None if weakest is None else
            {k:weakest[k] for k in ("angle_deg","transmission_deg")},
            "max_sampled_closure_error":max((r["closure_error"] for r in valid),default=None)}


def plot(model, rows, summary):
    valid = [r for r in rows if r["px"] is not None]
    # Choose a well-spread reference pose to explain the fixed and moving joints.
    pose = max(valid,key=lambda r:r["transmission_deg"],default=None)
    landmarks = [(0.,0.),(model.ground,0.)]
    if pose:
        landmarks.extend([(pose["ax"],pose["ay"]),(pose["bx"],pose["by"])])
    points = landmarks + [(r["px"],r["py"]) for r in valid]
    xmin,xmax = min(x for x,y in points), max(x for x,y in points)
    ymin,ymax = min(y for x,y in points), max(y for x,y in points)
    dx,dy = xmax-xmin, ymax-ymin
    span = max(dx,dy)
    width, height = dx/span, dy/span
    factor = min(700/width if width else float("inf"),300/height if height else float("inf"))

    def coords(x,y):
        return (400 + ((x-xmin)/span-width/2)*factor,
                240 - ((y-ymin)/span-height/2)*factor)

    def pair(x,y):
        sx,sy = coords(x,y)
        return f"{sx:.3f},{sy:.3f}"

    title = escape(model.name)
    label = escape(model.unit)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 480" role="img" aria-labelledby="title desc">',
           f'<title id="title">{title} · coupler trace</title>',
           '<desc id="desc">Coupler point trace and a representative assembly in a fixed XY plane. Disconnected sampled runs are drawn separately.</desc>',
           '<rect width="800" height="480" fill="#faf8f0"/>',
           '<g font-family="system-ui,sans-serif" fill="#172e36">',
           f'<text x="36" y="42" font-size="25" font-weight="bold">{title}</text>',
           f'<text x="36" y="66" font-size="15">{model.branch} assembly · {len(rows)} samples · dimensions in {label}</text>',
           '<path d="M36 79H764 M36 410H764" stroke="#b2b9b0"/>']
    out.append(f'<polyline points="{pair(*landmarks[0])} {pair(*landmarks[1])}" stroke="#40545c" stroke-dasharray="5 4" stroke-width="2" fill="none"/>')
    if pose:
        assembly = [landmarks[0],landmarks[2],landmarks[3],landmarks[1]]
        line = " ".join(pair(x,y) for x,y in assembly)
        out.append(f'<polyline points="{line}" fill="none" stroke="#7d898a" stroke-width="4"/>')
        for x,y in assembly:
            sx,sy = coords(x,y)
            out.append(f'<circle cx="{sx:.3f}" cy="{sy:.3f}" r="4.5" fill="#ffffff" stroke="#344851" stroke-width="2"/>')
        # A dashed line locates an offset tracer relative to the coupler pin.
        out.append(f'<polyline points="{pair(pose["ax"],pose["ay"])} {pair(pose["px"],pose["py"])}" stroke="#ab725e" stroke-dasharray="3 5" fill="none"/>')
    for segment, group in groupby(valid,key=lambda r:r["segment"]):
        run = list(group)
        line = " ".join(pair(r["px"],r["py"]) for r in run)
        out.append(f'<polyline data-segment="{segment}" points="{line}" fill="none" stroke="#a94425" stroke-width="2.8" stroke-linejoin="round"/>')
        sx,sy = coords(run[0]["px"],run[0]["py"])
        out.append(f'<circle cx="{sx:.3f}" cy="{sy:.3f}" r="3" fill="#a94425"/>')
    note = f'Gray assembly at {pose["angle_deg"]:.4g}° · rust trace of the coupler point' if pose else "No unique coupler position in this schedule."
    out.append(f'<text x="36" y="437" font-size="15">{note}</text>')
    counts = " · ".join(f'{n} {state}' for state,n in summary["counts"].items())
    segment_label = "trace segment" if summary["segments"] == 1 else "trace segments"
    out.append(f'<text x="36" y="460" font-size="13">{counts} · {summary["segments"]} {segment_label}</text></g></svg>')
    return "\n".join(out)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job",type=Path,help="JSON linkage, local tracer and degree schedule")
    parser.add_argument("--branch",choices=["open","crossed"],help="override the job assembly")
    parser.add_argument("--out",required=True,type=Path,help="new directory for frames.csv, trace.svg and summary.json")
    parser.add_argument("--min-transmission",type=float,default=0.,metavar="DEG",
                        help="report one-turn input windows meeting this acute transmission angle (0–90)")
    args = parser.parse_args()
    try:
        data = json.loads(args.job.read_text(encoding="utf-8"))
        model,angles = read_job(data,args.branch)
        rows = solve(model,angles)
        summary = summarize(model,rows,args.min_transmission)
        if args.out.exists():
            raise ValueError(f"destination already exists: {args.out}; choose a new directory")
        with TemporaryDirectory(dir=args.out.parent) as tmp:
            bundle = Path(tmp)/"bundle"
            bundle.mkdir()
            with (bundle/"frames.csv").open("w",encoding="utf-8",newline="") as file:
                writer = csv.DictWriter(file,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            (bundle/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n",encoding="utf-8")
            (bundle/"trace.svg").write_text(plot(model,rows,summary),encoding="utf-8")
            bundle.rename(args.out)
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2,f"linkage: {err}\n")
    print(f"{args.out}: {len(rows)} positions, {summary['segments']} trace segments")
    for status,count in summary["counts"].items():
        print(f"  {status:<14} {count}")
    if summary["minimum_sampled_transmission"]:
        r = summary["minimum_sampled_transmission"]
        print(f"  Smallest sampled transmission angle {r['transmission_deg']:.4g}° at input {r['angle_deg']:.5g}°")
    if args.min_transmission:
        print(f"  Operating windows for transmission ≥ {args.min_transmission:g}°:")
        intervals = summary["operating_windows"]["intervals_one_turn"]
        if not intervals:
            print("    No input angle qualifies.")
        for window in intervals:
            left = "[" if window["include_from"] else "("
            right = "]" if window["include_to"] else ")"
            print(f"    {left}{window['from_deg']:.7g}°, {window['to_deg']:.7g}°{right}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
