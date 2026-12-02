"""Cam Folio. Build a sampled disk-cam outline and a per-angle design audit."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from geometry import contact
from motion import read_design
from pressure import pressure_check


def sample(spec, step):
    if not math.isfinite(step) or not 0.01 <= step <= 30:
        raise ValueError("step must be 0.01 to 30 degrees")
    rows = []
    omega = spec.rpm * math.tau / 60
    for i, segment in enumerate(spec.segments, 1):
        n = max(8, math.ceil(segment.span_deg / step))
        for k in range(n+1):
            u = k / n
            angle = segment.start_deg + u * segment.span_deg
            s, v, a, j = segment.evaluate(u)
            surface_radius = spec.base + s
            c = contact(math.radians(angle), surface_radius + spec.roller, v, a,
                        spec.roller, surface_radius=surface_radius)
            rows.append(dict(segment=i, law=segment.law, angle_deg=angle,
                             side="right" if k == 0 else "left" if k == n else "interior",
                             lift_mm=s, ds_mm_per_rad=v, d2s_mm_per_rad2=a, d3s_mm_per_rad3=j,
                             velocity_mm_s=v*omega, acceleration_mm_s2=a*omega**2,
                             jerk_mm_s3=j*omega**3, pitch_x_mm=c.pitch_x, pitch_y_mm=c.pitch_y,
                             cam_x_mm=c.cam_x, cam_y_mm=c.cam_y, pressure_deg=c.pressure_deg,
                             pitch_curvature_per_mm=c.curvature, offset_factor=c.offset_factor,
                             pressure_exceeded=abs(c.pressure_deg) > spec.limit,
                             local_offset_risk=c.offset_factor <= 1e-12))
    return rows


def transitions(spec):
    result = []
    for i, after in enumerate(spec.segments):
        before = spec.segments[i-1]
        left, right = before.evaluate(1), after.evaluate(0)
        result.append(dict(angle_deg=after.start_deg, from_segment=(i-1)%len(spec.segments)+1,
                           to_segment=i+1, delta_d2s_mm_per_rad2=right[2]-left[2],
                           delta_d3s_mm_per_rad3=right[3]-left[3],
                           acceleration_jump=not math.isclose(left[2],right[2],rel_tol=1e-12,abs_tol=1e-12),
                           jerk_jump=not math.isclose(left[3],right[3],rel_tol=1e-12,abs_tol=1e-12)))
    return result


def at(row, key):
    return {"value": row[key], "segment": row["segment"], "angle_deg": row["angle_deg"], "side": row["side"]}


def summarize(spec, rows, step):
    peak = max(rows, key=lambda r:abs(r["pressure_deg"]))
    worst = min(rows, key=lambda r:r["offset_factor"])
    return dict(name=spec.name, geometry="external disk, centred translating follower, clockwise driver from +x",
                input_parameters=dict(base_radius_mm=spec.base, roller_radius_mm=spec.roller,
                                      rpm=spec.rpm, pressure_limit_deg=spec.limit),
                sampling=dict(max_step_deg=step, minimum_intervals_per_segment=8, rows=len(rows),
                              scope="sampled local extrema, both sides of each junction"),
                max_absolute_pressure_deg=abs(peak["pressure_deg"]), signed_pressure_at_peak=at(peak,"pressure_deg"),
                segment_pressure_analysis=pressure_check(spec),
                minimum_offset_factor=at(worst,"offset_factor"),
                rows_above_pressure_limit=sum(r["pressure_exceeded"] for r in rows),
                rows_at_local_offset_risk=sum(r["local_offset_risk"] for r in rows),
                transitions=transitions(spec))


def write_svg(path, rows):
    # A join is represented once, and Z supplies the final closing interval.
    points = [(r["cam_x_mm"],-r["cam_y_mm"]) for r in rows if r["side"] != "left"]
    left, top = (min(v[i] for v in points)-2 for i in (0,1))
    width, height = (max(v[i] for v in points)+2-origin for i,origin in ((0,left),(1,top)))
    commands = " ".join(f"{'M' if i == 0 else 'L'} {x:.12g} {y:.12g}" for i,(x,y) in enumerate(points))
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.12g}mm" height="{height:.12g}mm" '
        f'viewBox="{left:.12g} {top:.12g} {width:.12g} {height:.12g}">\n'
        '<title>Sampled external disk cam outline</title>\n'
        f'<path id="cam" d="{commands} Z" fill="none" stroke="black" stroke-width="0.15"/>\n</svg>\n',
        encoding="utf-8")


def export(spec, target, step):
    rows = sample(spec, step)
    report = summarize(spec, rows, step)
    if target.exists():
        raise ValueError(f"output path already exists: {target}; choose a new folder")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".camfolio-", dir=target.parent) as tmp:
        folder = Path(tmp)/"result"
        folder.mkdir()
        with (folder/"samples.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        (folder/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        write_svg(folder/"profile.svg", rows)
        os.rename(folder, target)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("design",type=Path,help="one-cycle JSON motion table")
    cli.add_argument("--out",required=True,type=Path,help="new output directory")
    cli.add_argument("--step",type=float,default=.5,help="maximum angular step in degrees (default 0.5)")
    cli.add_argument("--fail-on-risk",action="store_true",help="exit 3 after export on a refined or sampled pressure exceedance or sampled local offset risk")
    args = cli.parse_args()
    try:
        report = export(read_design(args.design), args.out, args.step)
    except (ValueError, OSError) as exc:
        cli.exit(2, f"camfolio: {exc}\n")
    refined = report["segment_pressure_analysis"]
    print(f"{report['name']} | refined |pressure| {refined['max_absolute_pressure_deg']:.8g} deg "
          f"at {refined['peak']['angle_deg']:.8g} deg | sampled {report['max_absolute_pressure_deg']:.8g} deg | "
          f"min offset factor {report['minimum_offset_factor']['value']:.5g}")
    print(f"{report['rows_above_pressure_limit']} pressure-limit rows, "
          f"{report['rows_at_local_offset_risk']} local offset-risk rows | {args.out}")
    print("Refined pressure limit " + ("exceeded" if refined["pressure_limit_exceeded"] else "met"))
    bound = refined["pressure_only_base_radius"]
    if bound["lower_bound_mm"] is None:
        print(f"Pressure-only base-radius bound: {bound['status']}")
    else:
        print(f"Pressure-only base-radius lower bound: {bound['lower_bound_mm']:.8g} mm")
    flagged = refined["pressure_limit_exceeded"] or report["rows_above_pressure_limit"] or report["rows_at_local_offset_risk"]
    return 3 if args.fail_on_risk and flagged else 0


if __name__ == "__main__":
    sys.exit(main())
