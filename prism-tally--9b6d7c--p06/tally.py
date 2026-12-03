"""Local CLI for collecting and tracing variable-radius inventory estimates."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

import sensitivity
from archive import reopen
from inventory import InputError, TIE, estimate


def publish(path, report):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".prism-", delete=False) as stream:
            tmp = Path(stream.name)
            json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def display(report):
    s = report["stand"]
    print(f"STAND   {s['ba_ft2_ac']:.3f} ft²/ac   {s['tpa']:.3f} trees/ac")
    print(f"{s['points']} completed points · {s['records']} tree records · "
          f"{s['zero_tally_points']} zero-tally points")
    print(f"{s['boundary_records']} exact boundaries · policy {report['boundary_policy']}")
    print("\nPOINT  | WEIGHTED TALLY |   FT²/AC | TREES/AC")
    for p in report["points"]:
        print(f"{p['point']:6} | {p['weighted_tally']:14g} | {p['ba_ft2_ac']:8.3f} | {p['tpa']:8.3f}")
    print("\nSPECIES (stand mean) |   FT²/AC | TREES/AC")
    for row in report["species"]:
        print(f"{row['species']:20} | {row['ba_ft2_ac']:8.3f} | {row['tpa']:8.3f}")


def trace(report, point, tree):
    for t in report["trees"]:
        if (t["point"], t["tree"]) != (point, tree):
            continue
        print(f"{point} / {tree} · {t['species']} · {t['dbh_in']} in DBH · BAF {t['baf_ft2_ac']:g}")
        print(f"{report['sources']['trees']['file']} row ending on line {t['source_line']}")
        if t["horizontal_ft"] is None:
            print(f"Field prism observation: {t['basis']}")
        else:
            print(f"Measured {t['distance_ft']} ft ({t['basis']})"
                  + (f", grade {t['slope_pct']}%" if t["basis"] == "slope" else ""))
            print(f"Horizontal {t['horizontal_ft']:.8g} ft · limit {t['limit_ft']:.8g} ft · "
                  f"limit minus horizontal {t['margin_ft']:+.8g} ft")
        print(f"Decision {t['decision']} · policy {report['boundary_policy']} · weight {t['weight']:g}")
        print(f"Stem basal area {t['stem_area_ft2']:.6g} ft² · full expansion {t['full_expansion_tpa']:.6g} trees/ac")
        print(f"At point: {t['point_ba_ft2_ac']:.6g} ft²/ac · {t['point_tpa']:.6g} trees/ac")
        print(f"Across {report['stand']['points']} points: {t['stand_ba_ft2_ac']:.6g} ft²/ac · "
              f"{t['stand_tpa']:.6g} trees/ac")
        return
    raise InputError(f"tree {point!r}/{tree!r} does not appear in this report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="import two CSVs and calculate a stand")
    run.add_argument("points", type=Path)
    run.add_argument("trees", type=Path)
    run.add_argument("--boundary", required=True, choices=TIE, help="weight for an exact tie")
    run.add_argument("--output", type=Path, required=True, help="JSON report, atomically replaced on success")
    inspect = sub.add_parser("trace", help="reopen a report and explain one tree")
    inspect.add_argument("report", type=Path)
    inspect.add_argument("point")
    inspect.add_argument("tree")
    verify = sub.add_parser("verify", help="recalculate every tree, point, species and stand total")
    verify.add_argument("report", type=Path)
    analyze = sub.add_parser("sensitivity", help="rank trees affected by a horizontal distance error band")
    analyze.add_argument("report", type=Path)
    analyze.add_argument("--horizontal-error-ft", required=True, help="symmetric error in horizontal feet")
    analyze.add_argument("--output", type=Path, help="optional JSON sensitivity report")
    args = parser.parse_args()
    try:
        if args.cmd == "run":
            if args.output.resolve() in (args.points.resolve(), args.trees.resolve()):
                raise InputError("choose an output path distinct from both inputs")
            report = estimate(args.points, args.trees, args.boundary)
            publish(args.output, report)
            display(report)
            print(f"\nAudit report → {args.output}")
        else:
            report = reopen(args.report)
            if args.cmd == "trace":
                trace(report, args.point, args.tree)
            elif args.cmd == "sensitivity":
                result = sensitivity.analyze(report, args.horizontal_error_ft)
                if args.output:
                    if args.output.resolve() == args.report.resolve():
                        raise InputError("choose an output path distinct from the field report")
                    publish(args.output, result)
                sensitivity.display(result)
            else:
                print(f"Verified {len(report['trees'])} tree records, {len(report['points'])} points, "
                      f"{len(report['species'])} species and stand totals · {report['format']}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
