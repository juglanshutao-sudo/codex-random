"""Audit ordered GTFS stop placement on one trip shape."""
import argparse
import csv
import json
import math
import sys
from zipfile import BadZipFile
from calibration import Calibration, value
from geometry import Path, fit
from gtfs import Feed


def audit(feed, trip_id, threshold):
    shape_id, calls, shape = feed.trip(trip_id)
    path = Path([r["coords"] for r in shape])
    nearest, ordered = fit(path, [r["coords"] for r in calls])
    scale = Calibration(shape, path.chain)
    last_declared = None
    rows = []
    for i, (call, near, match) in enumerate(zip(calls, nearest, ordered)):
        flags = []
        if i and near.along < nearest[i-1].along - 1e-7:
            flags.append("nearest-backtrack")
        if abs(match.along - near.along) > 1:
            flags.append("order-adjusted")
        if match.error > threshold:
            flags.append("off-shape")
        declared = value(call, f"stop sequence {call['stop_sequence']}")
        comparison = None
        if declared is not None:
            declared_m, warning = scale.interpolate(declared)
            comparison = {"feed_value": declared}
            if last_declared is not None and declared < last_declared:
                flags.append("declared-reversal")
            last_declared = declared
            if warning:
                flags.append(warning)
            else:
                delta = match.along - declared_m
                residual = math.dist(path.project(call["coords"]), path.point_at(declared_m))
                comparison.update(along_m=round(declared_m,2), fit_minus_declared_m=round(delta,2),
                                  residual_m=round(residual,2))
                if abs(delta) > threshold:
                    flags.append("declared-chainage-gap")
                if residual > threshold:
                    flags.append("declared-off-shape")
        start = shape[match.segment]["shape_pt_sequence"]
        end = shape[match.segment+1]["shape_pt_sequence"]
        rows.append(dict(sequence=call["stop_sequence"], stop_id=call["stop_id"],
                         name=call["name"], nearest_m=round(near.along, 2),
                         along_m=round(match.along, 2), residual_m=round(match.error, 2),
                         segment=[start, end], fraction=round(match.fraction, 8), declared=comparison, flags=flags))
    return dict(trip_id=trip_id, shape_id=shape_id, shape_length_m=round(path.length, 2),
                calibration=dict(status=scale.status, anchors=len(scale.values)),
                threshold_m=threshold, stops=rows, rms_m=round(math.sqrt(
                    sum(p.error**2 for p in ordered) / len(ordered)), 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("trips", help="list trip and shape IDs")
    listing.add_argument("feed")
    check = sub.add_parser("audit", help="fit visited stops onto a trip's shape")
    check.add_argument("feed", help="GTFS directory or root-level ZIP")
    check.add_argument("trip_id")
    check.add_argument("--threshold", type=float, default=100, metavar="METRES")
    check.add_argument("--json", action="store_true", help="write a JSON report")
    check.add_argument("--fail-on-distance", action="store_true", help="exit 1 when a stop exceeds threshold")
    args = parser.parse_args()
    try:
        with Feed(args.feed) as feed:
            if args.command == "trips":
                writer = csv.writer(sys.stdout, lineterminator="\n")
                writer.writerow(("trip_id","shape_id"))
                writer.writerows((r["trip_id"],r["shape_id"]) for r in feed.trips())
                return 0
            if not (math.isfinite(args.threshold) and args.threshold >= 0):
                raise ValueError("--threshold must be a finite nonnegative number")
            report = audit(feed, args.trip_id, args.threshold)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(f"{report['trip_id']}   shape {report['shape_id']}   {report['shape_length_m']:.1f} m")
            print("seq  stop                 nearest m    fitted m  offset m  feed gap m   findings")
            for r in report["stops"]:
                gap = (r["declared"] or {}).get("fit_minus_declared_m")
                gap_text = f"{gap:+.1f}" if gap is not None else "·"
                print(f"{r['sequence']:>3}  {r['stop_id']:<18} {r['nearest_m']:>10.1f} "
                      f"{r['along_m']:>11.1f} {r['residual_m']:>9.1f} {gap_text:>11}   {', '.join(r['flags']) or '·'}")
            print(f"{len(report['stops'])} visits   RMS offset {report['rms_m']:.2f} m")
        return int(args.fail_on_distance and any("off-shape" in r["flags"] for r in report["stops"]))
    except (OSError, ValueError, BadZipFile, csv.Error) as error:
        print(f"servicefold: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
