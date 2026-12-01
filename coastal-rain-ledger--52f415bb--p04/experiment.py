"""Reproduce the deterministic coastline experiment or replay one condition."""
import argparse
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from ledger import AREA_SCALE, remap, save_json, save_rows


@dataclass(frozen=True)
class Scenario:
    source_shape: tuple = (3, 2)  # nx, ny
    target_shape: tuple = (8, 5)
    west: float = 174.
    south: float = 43.
    north: float = 51.
    boundary: float = .48
    slope: float = .8
    shift: float = 0.
    east_wet: bool = False
    gradient: bool = False
    crop: tuple = (0.,1.)


def scenarios():
    base = Scenario()
    half = replace(base,source_shape=(1,1),target_shape=(2,1),boundary=.5,slope=0)
    cases = {"half-west": half, "half-east": replace(half,east_wet=True),
             "cropped-half": replace(half,crop=(0.,.5)), "all-dry": replace(base,boundary=-2.),
             "all-wet": replace(base,boundary=2.), "aligned": replace(base,target_shape=base.source_shape)}
    for zone,lat in (("mid",(43,51)),("polar",(80,88))):
        for coast,slope in (("fall",-.9),("vertical",0.),("rise",.8)):
            for grid,shift in (("edge",0.),("offset",.35)):
                for rain,gradient in (("flat",False),("step",True)):
                    cases[f"{zone}-{coast}-{grid}-{rain}"] = replace(
                        base,south=lat[0],north=lat[1],slope=slope,shift=shift,gradient=gradient)
    return cases


def wet_strip(rect, boundary, slope):
    """Analytic integral of clipped strip width, in normalized equal-area coordinates."""
    w,e,s,n = rect
    def width(y):
        return min(e-w, max(0., boundary+slope*(y-.5)-w))
    cuts = [s,n]
    if slope:
        cuts.extend(y for edge in (w,e) if s < (y := (edge-boundary)/slope+.5) < n)
    cuts.sort()
    return math.fsum((b-a)*(width(a)+width(b))/2 for a,b in zip(cuts,cuts[1:]))


def wet_polygon(rect, boundary, slope):
    """Independent oracle: clip the reference polygon then apply shoelace."""
    w,e,s,n = rect
    polygon = [(w,s),(e,s),(e,n),(w,n)]
    clipped = []
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        da = a[0]-boundary-slope*(a[1]-.5)
        db = b[0]-boundary-slope*(b[1]-.5)
        if da <= 0:
            clipped.append(a)
        if (da<0<db) or (db<0<da):
            t = da/(da-db)
            clipped.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    if len(clipped)<3:
        return 0.
    # Translate to a nearby origin before evaluating polygon area.
    xy = [(x-w,y-s) for x,y in clipped]
    return abs(math.fsum(x*v-u*y for (x,y),(u,v) in zip(xy,xy[1:]+xy[:1])))/2


def edges(n, shift=0., start=0., end=1.):
    return [start] + [start+(end-start)*(i+shift)/n for i in range(1,n)] + [end]


def tiles(xs, ys):
    for j,(s,n) in enumerate(zip(ys,ys[1:])):
        for i,(w,e) in enumerate(zip(xs,xs[1:])):
            yield j,i,(w,e,s,n)


def evaluate(name, spec):
    sx, sy = [edges(n) for n in spec.source_shape]
    tx = edges(spec.target_shape[0],spec.shift,*spec.crop)
    ty = edges(spec.target_shape[1],-spec.shift)
    z0,z1 = [math.sin(math.radians(x)) for x in (spec.south,spec.north)]
    area_scale = 12*(z1-z0)*AREA_SCALE
    def grid(xs,ys):
        return {"lon":[(spec.west+12*x+180)%360-180 for x in xs],
                "lat":[math.degrees(math.asin(z0+y*(z1-z0))) for y in ys]}
    nx,ny = spec.source_shape
    source = grid(sx,sy)
    fractions = [[0.]*nx for _ in range(ny)]
    depths = [[0.]*nx for _ in range(ny)]
    for j,i,r in tiles(sx,sy):
        w,e,s,n = r
        wet_fraction = wet_strip(r,spec.boundary,spec.slope)/((e-w)*(n-s))
        wet_fraction = min(1.,max(0.,wet_fraction))
        fractions[j][i] = 1-wet_fraction if spec.east_wet else wet_fraction
        depths[j][i] = 4. + 3*i + 2*j if spec.gradient else 10.
    source.update(wet_fraction=fractions,depth_mm=depths)
    case = dict(source=source,target=grid(tx,ty))
    rows,summary = remap(case)
    full_depth = max(max(r) for r in depths)
    for row, (_,_,(w,e,s,n)) in zip(rows,tiles(tx,ty)):
        # Work in fixture coordinates rather than using the production overlap routine.
        oracle = 0.
        for j,i,(sw,se,ss,sn) in tiles(sx,sy):
            ow,oe,os,on = max(w,sw), min(e,se), max(s,ss), min(n,sn)
            if ow>=oe or os>=on:
                continue
            wet = wet_polygon((ow,oe,os,on),spec.boundary,spec.slope)
            if spec.east_wet:
                wet = (oe-ow)*(on-os)-wet
            oracle += wet*area_scale*depths[j][i]/1000
        scale = row["area_m2"]*full_depth/1000
        row.update(case=name,truth_m3=oracle,
                   error_per_full_target=(row["volume_m3"]-oracle)/scale,
                   nearest_error_per_full_target=(row["nearest_m3"]-oracle)/scale,
                   bound_width_per_full_target=(row["upper_m3"]-row["lower_m3"])/scale,
                   bound_miss=int(oracle < row["lower_m3"]-1e-11*scale or oracle > row["upper_m3"]+1e-11*scale))
    summary.update(case=name,cells=len(rows),truth_total_m3=math.fsum(r["truth_m3"] for r in rows),
                   peak_normalized_error=max(abs(r["error_per_full_target"]) for r in rows),
                   peak_nearest_error=max(abs(r["nearest_error_per_full_target"]) for r in rows),
                   max_bound_width=max(r["bound_width_per_full_target"] for r in rows),
                   bound_misses=sum(r["bound_miss"] for r in rows))
    # Regrid again using only saved fractions and depths; this loses subcell geometry.
    if spec.crop==(0.,1.):
        width = spec.target_shape[0]
        def matrix(key):
            return [[r[key] for r in rows[k:k+width]] for k in range(0,len(rows),width)]
        rt_source = {**case["target"], "wet_fraction":matrix("wet_fraction"),"depth_mm":matrix("wet_depth_mm")}
        back,_ = remap({"source":rt_source,"target":{"lon":source["lon"],"lat":source["lat"]}})
        summary["roundtrip_peak_whole_mm"] = max(
            abs(r["whole_depth_mm"]-fractions[r["row"]][r["col"]]*depths[r["row"]][r["col"]]) for r in back)
    else:
        summary["roundtrip_peak_whole_mm"] = None
    return rows,summary,case


def run(out, name=None):
    catalog = scenarios()
    selected = {name:catalog[name]} if name else catalog
    out.mkdir(parents=True,exist_ok=True)
    raw, summaries = [],[]
    for key,spec in selected.items():
        rows,summary,case = evaluate(key,spec)
        raw.extend(rows)
        summaries.append(summary)
        if name:
            save_json(out/"input.json",case)
    save_rows(out/"cells.csv",raw)
    save_rows(out/"conditions.csv",summaries)
    save_json(out/"conditions.json",{key:asdict(spec) for key,spec in selected.items()})
    report = dict(cases=len(summaries),cells=len(raw),bound_misses=sum(r["bound_miss"] for r in raw),
                  max_relative_closure=max((r["relative_closure"] for r in summaries if r["relative_closure"] is not None),default=None),
                  half_west_peak=next((r["peak_normalized_error"] for r in summaries if r["case"]=="half-west"),None))
    save_json(out/"results.json",report)
    return report


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--case",choices=scenarios())
    args = parser.parse_args()
    print(json.dumps(run(args.out,args.case),indent=2))
