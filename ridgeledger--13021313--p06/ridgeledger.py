#!/usr/bin/env python3
"""Audit recorded GPX 1.1 track elevations using only Python's standard library."""
import argparse
import csv
import hashlib
import itertools
import json
import re
import sys
from decimal import Decimal, localcontext
from pathlib import Path
from xml.etree import ElementTree as ET

from swings import trace_swings


NS = "{http://www.topografix.com/GPX/1/1}"
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
METRICS = ("raw_gain_m", "raw_loss_m", "filtered_gain_m", "filtered_loss_m")
COUNTS = ("point_count", "usable_points", "comparable_pairs", "missing_points", "invalid_points")
ZERO = Decimal(0)


def metres(text):
    if text is None:
        raise ValueError("missing decimal")
    s = text.strip()
    if len(s) > 64 or not NUMBER.fullmatch(s):
        raise ValueError("expected a decimal of up to 64 characters")
    return Decimal(s)


def threshold_arg(text):
    try:
        value = metres(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if value < 0:
        raise argparse.ArgumentTypeError("threshold must be zero or greater")
    return value


def read_point(item):
    values = item.findall(NS + "ele")
    if not values:
        return "missing", None
    if len(values) != 1:
        return "invalid", None
    try:
        return "usable", metres(values[0].text)
    except ValueError:
        return "invalid", None


def totals(rows):
    result = {key: sum(r[key] for r in rows) for key in COUNTS}
    for metric in METRICS:
        result[metric] = (sum((r[metric] for r in rows if r[metric] is not None), ZERO)
                          if result["comparable_pairs"] else None)
    return result


def gain_loss(changes):
    gain = loss = ZERO
    for delta in changes:
        if delta > 0:
            gain += delta
        else:
            loss -= delta
    return gain, loss


def analyse_segment(segment, track_id, segment_id, threshold, policy):
    points = [read_point(point) for point in segment.findall(NS + "trkpt")]
    runs = []
    gaps = []
    for kind, group in itertools.groupby(enumerate(points, 1), key=lambda pair: pair[1][0]):
        block = [(i, sample[1]) for i, sample in group]
        bounds = {"from_point": block[0][0], "to_point": block[-1][0]}
        if kind != "usable":
            gaps.append({**bounds, "reason": kind})
            continue
        turns = trace_swings(block, threshold, policy)
        raw = gain_loss(b[1] - a[1] for a, b in itertools.pairwise(block))
        filtered = gain_loss(t["delta_m"] for t in turns)
        pairs = len(block) - 1
        metrics = dict(zip(METRICS, (*raw, *filtered) if pairs else (None,) * 4))
        runs.append({
            "run": len(runs) + 1, **bounds, "point_count": len(block), "usable_points": len(block),
            "comparable_pairs": pairs, "missing_points": 0, "invalid_points": 0,
            **metrics, "turns": turns,
        })
    summary = totals(runs)
    summary.update(point_count=len(points), missing_points=sum(k == "missing" for k, _ in points),
                   invalid_points=sum(k == "invalid" for k, _ in points))
    return {"track": track_id, "segment": segment_id, **summary, "gaps": gaps, "runs": runs}


def audit(source, threshold, policy):
    root = ET.fromstring(source)
    if root.tag != NS + "gpx" or root.get("version") != "1.1":
        raise ValueError("expected a GPX 1.1 document with its standard namespace")
    tracks = root.findall(NS + "trk")
    if not tracks:
        raise ValueError("no GPX tracks found; waypoints and routes have no track segments")
    # Supports mixed 64-character integer/fraction inputs without rounding their differences.
    with localcontext() as ctx:
        ctx.prec = 160
        segments = [
            analyse_segment(seg, ti, si, threshold, policy)
            for ti, track in enumerate(tracks, 1)
            for si, seg in enumerate(track.findall(NS + "trkseg"), 1)
        ]
        summary = totals(segments)
    return {
        "format_version": 1, "input_sha256": hashlib.sha256(source).hexdigest(),
        "threshold_m": threshold, "endpoint_policy": policy,
        "track_count": len(tracks), "segment_count": len(segments),
        "summary": summary, "segments": segments,
    }


def decimal_text(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def write_csv(report, stream):
    fields = ("row", "threshold_m", "endpoint_policy", "input_sha256", "track", "segment", "run",
              "from_point", "to_point", "decision_point", "reason", "from_m", "to_m", "delta_m",
              *COUNTS, *METRICS)
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    base = {key: report[key] for key in ("threshold_m", "endpoint_policy", "input_sha256")}

    def row(kind, values, **ids):
        data = {**base, **values, **ids, "row": kind}
        writer.writerow({k: decimal_text(v) if isinstance(v, Decimal) else v for k, v in data.items()})

    row("total", report["summary"])
    for seg in report["segments"]:
        ids = {"track": seg["track"], "segment": seg["segment"]}
        row("segment", seg)
        for gap in seg["gaps"]:
            row("gap", gap, **ids)
        for run in seg["runs"]:
            row("run", run, **ids)
            for turn in run["turns"]:
                row("turn", turn, **ids, run=run["run"])


def text_report(report):
    s = report["summary"]

    def pretty(value):
        return "unavailable" if value is None else f"{value:,.2f} m"

    print(f'RidgeLedger   |   threshold {decimal_text(report["threshold_m"])} m   |   {report["endpoint_policy"]} endpoints')
    print(f'{report["track_count"]} tracks, {report["segment_count"]} segments, '
          f'{s["usable_points"]}/{s["point_count"]} usable points, {s["comparable_pairs"]} adjacent pairs')
    print(f'Raw        gain {pretty(s["raw_gain_m"])}   loss {pretty(s["raw_loss_m"])}')
    print(f'Filtered   gain {pretty(s["filtered_gain_m"])}   loss {pretty(s["filtered_loss_m"])}')
    for seg in report["segments"]:
        tag = f'T{seg["track"]}/S{seg["segment"]}'
        print(f'{tag}   {len(seg["runs"])} runs   {sum(len(r["turns"]) for r in seg["runs"])} legs'
              f'   gain {pretty(seg["filtered_gain_m"])}   loss {pretty(seg["filtered_loss_m"])}')
        for gap in seg["gaps"]:
            print(f'  points {gap["from_point"]}–{gap["to_point"]}   {gap["reason"]} elevation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="GPX 1.1 file")
    parser.add_argument("--threshold", default=Decimal("5"), type=threshold_arg, metavar="METRES",
                        help="minimum vertical reversal, inclusive (default 5 m)")
    parser.add_argument("--endpoints", choices=("qualified", "include"), default="qualified",
                        help="retain qualified swings, or also include boundary residuals")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    args = parser.parse_args()
    try:
        report = audit(args.input.read_bytes(), args.threshold, args.endpoints)
    except (ET.ParseError, OSError, ValueError) as exc:
        parser.exit(2, f"ridgeledger: {exc}\n")
    if args.format == "csv":
        write_csv(report, sys.stdout)
    elif args.format == "json":
        print(json.dumps(report, default=decimal_text, indent=2))
    else:
        text_report(report)


if __name__ == "__main__":
    main()
