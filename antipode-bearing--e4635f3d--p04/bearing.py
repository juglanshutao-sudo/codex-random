#!/usr/bin/env python3
"""Offline endpoint-error experiment for shortest-path bearings."""
import argparse
import csv
import json
import math
from pathlib import Path
from geodesy import Geodesic, angle, cut_crossings, sphere_bearing

WGS = None
SPHERE = None
MIN_REDUCED_LENGTH = 1e-8  # metres; conservative reporting floor for the linear prediction
POSTHOC_MAX_SCALE = .05


def records(earth, label, start, center, radius, number, phase=0):
    base = earth.inverse(start, center)
    base_kind = earth.multiplicity(start, center, base)
    sphere0 = sphere_bearing(start, center)
    out = []
    for k in range(number):
        heading = (phase + 360 * k / number) % 360
        end, arrival = earth.direct(center, heading, radius)
        route = earth.inverse(start, end)
        end_kind = earth.multiplicity(start, end, route)
        sphere1 = sphere_bearing(start, end)
        cross = radius * math.sin(math.radians(heading - base.a2))
        unique = base_kind == end_kind == "unique"
        observed = angle(route.a1 - base.a1) if unique else None
        predicted = math.degrees(cross / base.m) if unique and abs(base.m) > MIN_REDUCED_LENGTH else None
        sphere = angle(sphere1 - sphere0) if None not in (sphere0, sphere1) else None
        crossings = cut_crossings(earth, start, center, end, heading, arrival, radius) if unique else None
        relation = ("base_" + base_kind if base_kind != "unique" else "end_" + end_kind
                    if end_kind != "unique" else "flip" if crossings % 2 else "same")
        # Center-to-start azimuth is the reverse of the incoming geodesic direction.
        # Count transit through the interior, separately from an endpoint at the start.
        origin_transit = (unique and 0 < base.s < radius
                          and abs(angle(heading - base.a2 - 180)) <= 1e-9)
        out.append(dict(case=label, model="sphere" if earth.sphere else "WGS84",
                        start_lat=start[0], start_lon=start[1], center_lat=center[0], center_lon=center[1],
                        radius_m=radius, direction_deg=heading, east_m=radius*math.sin(math.radians(heading)),
                        north_m=radius*math.cos(math.radians(heading)), end_lat=end[0], end_lon=end[1],
                        base_s_m=base.s, base_azi1_deg=base.a1, base_azi2_deg=base.a2, m12_m=base.m,
                        moved_s_m=route.s, moved_azi1_deg=route.a1, distance_change_m=route.s-base.s,
                        transverse_m=cross, change_deg=observed, linear_deg=predicted, sphere_deg=sphere,
                        lin_error_deg=None if predicted is None else abs(angle(predicted-observed)),
                        sphere_error_deg=None if None in (sphere,observed) else abs(angle(sphere-observed)),
                        base_solutions=base_kind, end_solutions=end_kind,
                        alt_base_azi1_deg=base.a2 if base_kind == "double" else None,
                        alt_end_azi1_deg=route.a2 if end_kind == "double" else None,
                        crossings=crossings, relation=relation, origin_transit=origin_transit))
    return out


def q90(vals):
    if not vals:
        return None
    vals = sorted(vals)
    idx = .90*(len(vals)-1)
    lo = math.floor(idx)
    return vals[lo] + (vals[math.ceil(idx)]-vals[lo])*(idx-lo)


def group(rows, side_m):
    first = rows[0]
    valid = [r for r in rows if r["change_deg"] is not None]
    same = [r for r in valid if r["relation"] == "same"]
    flip = [r for r in valid if r["relation"] == "flip"]
    def quant(key, sample):
        return q90([abs(r[key]) for r in sample if r[key] is not None])
    amp = quant("change_deg", same)
    err = quant("lin_error_deg", same)
    ratio = None if not amp or err is None else err / amp
    # Geometrically selected cells, before examining the observed residuals.
    h1 = (first["model"] == "WGS84" and first["radius_m"] * 100 <= abs(side_m)+1e-8
          and len(same) == len(rows))
    if not h1:
        status = "outside_selection"
    elif ratio is None:
        status = "unestimable"
    else:
        status = "pass" if ratio < .05 else "fail"
    scale = (first["radius_m"]/abs(first["m12_m"])
             if first["base_solutions"] == "unique" and first["m12_m"] else None)
    posthoc = h1 and scale is not None and scale <= POSTHOC_MAX_SCALE
    if first["base_solutions"] != "unique":
        linear_status = "ambiguous_base"
    elif abs(first["m12_m"]) <= MIN_REDUCED_LENGTH:
        linear_status = "below_reduced_length_floor"
    elif not same:
        linear_status = "no_same_branch_directions"
    elif not amp:
        linear_status = "no_resolvable_amplitude"
    else:
        linear_status = "available"
    def circular_center(items):
        if not items:
            return None
        radians = [math.radians(r["moved_azi1_deg"]) for r in items]
        x, y = sum(map(math.cos,radians)), sum(map(math.sin,radians))
        return math.degrees(math.atan2(y,x)) if math.hypot(x,y)>1e-12*len(items) else None
    return dict(case=first["case"],model=first["model"],radius_m=first["radius_m"],
                meridional_offset_m=side_m, directions=len(rows), comparable=len(valid),
                same=len(same), flips=len(flip), ambiguous=len(rows)-len(valid),
                flip_share=len(flip)/len(valid) if valid else None,
                same_cluster_azi1_deg=circular_center(same),flip_cluster_azi1_deg=circular_center(flip),
                max_abs_distance_change_m=max(abs(r["distance_change_m"]) for r in rows),
                max_abs_change_deg=max((abs(r["change_deg"]) for r in valid),default=None),
                same_q90_change_deg=amp, same_q90_lin_error_deg=err, same_error_ratio=ratio,
                all_q90_lin_error_deg=quant("lin_error_deg",valid),all_q90_sphere_error_deg=quant("sphere_error_deg",valid),
                base_s_m=first["base_s_m"], m12_m=first["m12_m"], radius_over_m12=scale,
                origin_transits=sum(r["origin_transit"] for r in rows), linear_status=linear_status,
                h1_eligible=h1,h1_status=status,h1_pass=ratio<.05 if h1 and ratio is not None else None,
                posthoc_scale_eligible=posthoc,
                posthoc_pass=ratio<.05 if posthoc and ratio is not None else None)


def write_csv(path, rows):
    with path.open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def offset(earth, p, metres):
    return earth.direct(p,0,metres)[0] if metres else p


def cases():
    a=(10,0)
    for label, earth in [("ordinary-sphere",SPHERE),("ordinary-WGS84",WGS)]:
        yield label,earth,(40.64,-73.78),(1.36,103.99)
    for label,lon,metres in [
        ("south-100m",179.99,-100),("south-2m",179.99,-2),("north-0.25m",179.99,.25),
        ("exact-cut",179.99,0),("north-2m",179.99,2),("north-100m",179.99,100),
        ("edge-0.25m",179.41,.25),("outside-cut",179.0,.25)]:
        yield label,WGS,a,offset(WGS,(-10,lon),metres)


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    dataset=list(cases()) if args.command == "study" else [
        ("custom",WGS,tuple(args.start),offset(WGS,tuple(args.end),args.north_offset))]
    raw,summary=[],[]
    for label,earth,start,center in dataset:
        sep=earth.inverse((-start[0],center[1]),center).s
        sep=math.copysign(sep, start[0]+center[0])
        for radius in args.radii:
            rows=records(earth,label,start,center,radius,args.directions)
            raw.extend(rows)
            summary.append(group(rows,sep))
    write_csv(args.out/"directions.csv",raw)
    write_csv(args.out/"summary.csv",summary)
    if args.command == "study":
        # Sample number and angular origin sensitivity; these are deterministic grids.
        fine=[]
        for label,earth,start,center in dataset:
            if label not in ["north-0.25m","edge-0.25m","outside-cut"]:
                continue
            for n in (32,128,256):
                for phase in (0,180/n):
                    trial=group(records(earth,label,start,center,1,n,phase),.25)
                    fine.append(dict(case=label,directions=n,phase_deg=phase,flip_share=trial["flip_share"],
                                     max_abs_change_deg=trial["max_abs_change_deg"]))
        write_csv(args.out/"grid_check.csv",fine)
    h1=[r for r in summary if r["h1_eligible"]]
    witnesses=[r for r in raw if r["relation"]=="flip" and abs(r["change_deg"])>150
               and abs(r["distance_change_m"])<20]
    witness=max(witnesses,key=lambda r:abs(r["change_deg"]),default=None)
    result=dict(backend=WGS.backend,rows=len(raw),cells=len(summary),h1_eligible=len(h1),
                h1_tested=sum(r["h1_pass"] is not None for r in h1),
                h1_unestimable=sum(r["h1_status"]=="unestimable" for r in h1),
                h1_pass=sum(r["h1_status"]=="pass" for r in h1),
                h1_fail=sum(r["h1_status"]=="fail" for r in h1),h1_max_ratio=max(
                    (r["same_error_ratio"] for r in h1 if r["same_error_ratio"] is not None),default=None),
                h2_witness=witness)
    (args.out/"result.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print(f"{len(raw)} 次逆解扰动 · {len(summary)} 个条件 · {WGS.backend}")
    if h1:
        print(f"H1 几何入选 {len(h1)}，可检验 {result['h1_tested']}，通过 {result['h1_pass']}，"
              f"失败 {result['h1_fail']}，不可估 {result['h1_unestimable']}")
        if result["h1_max_ratio"] is not None:
            print(f"最大分位数比 {result['h1_max_ratio']:.3g}")
    if witness:
        print(f"H2 反例 {witness['case']}，方位差 {witness['change_deg']:+.7f}°，距离差 {witness['distance_change_m']:+.8f} m")
    print("条件                 半径 m    另支/可比     最大方位差   经过起点   r/|m12|    H1 / 一阶指标")
    status_names = {"available":"可估", "ambiguous_base":"基准多解",
                    "no_same_branch_directions":"无同支方向", "no_resolvable_amplitude":"零可辨幅度",
                    "below_reduced_length_floor":"约化长度低于报告精度"}
    decisions = {"outside_selection":"未入选", "unestimable":"不可估", "pass":"通过", "fail":"失败"}
    for r in summary:
        most = "多解" if r["max_abs_change_deg"] is None else f"{r['max_abs_change_deg']:.7g}°"
        scale = "—" if r["radius_over_m12"] is None else f"{r['radius_over_m12']:.3g}"
        print(f"{r['case']:19} {r['radius_m']:6g}    {r['flips']:3}/{r['comparable']:<3}      "
              f"{most:>10}   {r['origin_transits']:3}   {scale:>9}    {decisions[r['h1_status']]} / {status_names[r['linear_status']]}")
    return result


def main():
    global WGS,SPHERE
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("study","point"):
        cmd=sub.add_parser(name)
        cmd.add_argument("--out",type=Path,required=True)
        cmd.add_argument("--radii",type=float,nargs="+",default=[.1,1,10],metavar="METRES")
        cmd.add_argument("--directions",type=int,default=32)
        if name=="point":
            cmd.add_argument("--start",nargs=2,type=float,required=True,metavar=("LAT","LON"))
            cmd.add_argument("--end",nargs=2,type=float,required=True,metavar=("LAT","LON"))
            cmd.add_argument("--north-offset",type=float,default=0,help="signed meridional adjustment of the end point in metres")
    args=parser.parse_args()
    if not 4<=args.directions<=4096:
        parser.error("directions 必须在 4 至 4096 之间")
    if not all(0<r<=100000 for r in args.radii):
        parser.error("radii 必须是 (0,100000] 范围内的米数")
    if args.command=="point":
        for lat,lon in (args.start,args.end):
            if not (-90<=lat<=90 and math.isfinite(lon)):
                parser.error("纬度应在 ±90° 内，经度须有限")
        if not math.isfinite(args.north_offset):
            parser.error("north-offset 须为有限米数")
    try:
        WGS,SPHERE=Geodesic(),Geodesic(sphere=True)
        run(args)
    except (OSError, RuntimeError) as exc:
        parser.exit(2,f"运行失败：{exc}\n")


if __name__=="__main__":
    main()
