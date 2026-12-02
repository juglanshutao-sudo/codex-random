"""Conservative remapping on meridian/parallel cells of a sphere."""
import argparse
import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

RADIUS = 6_371_000.0
AREA_SCALE = RADIUS ** 2 * math.pi / 180  # degrees longitude × sine latitude


def number(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} must be a finite number")
    return float(x)


@dataclass(frozen=True)
class Rect:
    west: float
    east: float
    south: float  # sine latitude
    north: float

    @property
    def area(self):
        return (self.east-self.west) * (self.north-self.south) * AREA_SCALE

    def overlaps(self, target):
        """Yield overlap rectangles in this cell's unwrapped longitude frame."""
        lo, hi = max(self.south, target.south), min(self.north, target.north)
        if lo >= hi:
            return
        for shift in (-360, 0, 360):
            west = max(self.west, target.west + shift)
            east = min(self.east, target.east + shift)
            if east > west:
                yield Rect(west, east, lo, hi)

    def center(self):
        return (math.radians((self.west+self.east)/2),
                (math.asin(self.south)+math.asin(self.north))/2)


def geometry(grid):
    raw_lons = [number(v, "lon") for v in grid["lon"]]
    lats = [number(v, "lat") for v in grid["lat"]]
    if len(raw_lons) < 2 or len(lats) < 2:
        raise ValueError("each axis needs at least two edges")
    if any(not -90 <= v <= 90 for v in lats) or any(b <= a for a,b in zip(lats,lats[1:])):
        raise ValueError("latitude edges must increase within [-90,90]")
    lons = [(raw_lons[0]+180) % 360-180]
    for a,b in zip(raw_lons,raw_lons[1:]):
        delta = b-a
        if delta < 0:
            delta += 360
        if not 0 < delta <= 360:
            raise ValueError("longitude edges must run eastwards; use +360 for a whole circle")
        lons.append(lons[-1]+delta)
    # A trip around the globe ends at the initial meridian. Avoid summing
    # rounded widths to decide whether this is a second trip around Earth.
    wrapped_steps = sum(b < a for a,b in zip(raw_lons, raw_lons[1:]))
    span = math.fsum((raw_lons[-1], -raw_lons[0], 360.0*wrapped_steps))
    if span == 360:
        lons[-1] = lons[0] + 360.0
    if span > 360:
        raise ValueError("longitude span exceeds one turn")
    sins = [math.sin(math.radians(lat)) for lat in lats]
    cells = [(j,i,Rect(w,e,s,n)) for j,(s,n) in enumerate(zip(sins,sins[1:]))
             for i,(w,e) in enumerate(zip(lons,lons[1:]))]
    if any(cell.area == 0 for _,_,cell in cells):
        raise ValueError("cell collapses at floating-point latitude precision")
    return cells, Rect(lons[0],lons[-1],sins[0],sins[-1])


def source_cells(grid):
    cells, _ = geometry(grid)
    ny, nx = len(grid["lat"])-1, len(grid["lon"])-1
    for name in ("wet_fraction","depth_mm"):
        matrix = grid[name]
        if not isinstance(matrix,list) or len(matrix) != ny or any(not isinstance(r,list) or len(r)!=nx for r in matrix):
            raise ValueError(f"{name} must have shape {ny} by {nx}")
    sources = []
    for j,i,rect in cells:
        fraction = number(grid["wet_fraction"][j][i], "wet_fraction")
        raw_depth = grid["depth_mm"][j][i]
        depth = 0 if fraction == 0 and raw_depth is None else number(raw_depth,"depth_mm")
        if not 0 <= fraction <= 1 or depth < 0:
            raise ValueError("wet_fraction must be within [0,1] and depth_mm nonnegative")
        sources.append((rect,fraction,depth))
    return sources


def central_chord2(a, b):
    lon, lat = a
    x, y = b
    return math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2


def support_bounds(area, fraction, overlap):
    """Sharp wet-area bounds for a subset with known measure."""
    wet = fraction*area
    # Subtract from the smaller total to preserve nearly dry identity cells
    # and narrow intersections of near-fully-wet cells.
    if overlap >= wet:
        lower = wet - (area - overlap)
    else:
        lower = overlap - (1.-fraction)*area
    upper = min(wet, overlap)
    return max(0., min(lower, upper)), upper


def remap(case):
    sources = source_cells(case["source"])
    targets, domain = geometry(case["target"])
    centers = [rect.center() for rect,_,_ in sources]
    rows = []
    for j,i,target in targets:
        seen = wet = volume = lower = upper = 0.
        for rect,fraction,depth in sources:
            pieces = list(rect.overlaps(target))
            overlap = min(rect.area, target.area, math.fsum(p.area for p in pieces))
            if not overlap:
                continue
            # A dateline can split ONE source–target intersection into two pieces.
            # Apply support bounds once to their combined area.
            wet_source = fraction*rect.area
            seen += overlap
            wet += fraction*overlap
            volume += depth/1000*fraction*overlap
            lower += depth/1000*support_bounds(rect.area, fraction, overlap)[0]
            upper += depth/1000*min(wet_source, overlap)
        # Disjoint intersections sum to at most the target area. Project last-bit
        # roundoff back onto the known physical support before exporting it.
        seen = min(seen,target.area)
        wet = min(wet,seen)
        nearest_volume = 0.
        if seen:
            center = target.center()
            nearest = min(range(len(centers)),key=lambda k: central_chord2(centers[k],center))
            _,f,d = sources[nearest]
            nearest_volume = f*d/1000*seen
        rows.append(dict(row=j, col=i, area_m2=target.area, sampled_m2=seen, wet_m2=wet,
                         wet_fraction=wet/target.area, volume_m3=volume, lower_m3=lower,
                         upper_m3=upper, whole_depth_mm=1000*volume/target.area,
                         wet_depth_mm=1000*volume/wet if wet else None,
                         nearest_m3=nearest_volume, truth_m3=None,
                         status="outside" if not seen else "dry" if not wet else "observed"))
    total = math.fsum(r["volume_m3"] for r in rows)
    # Cropped cases compare both sides on their shared support under the declared model.
    common = math.fsum(f*d/1000*math.fsum(p.area for p in rect.overlaps(domain))
                       for rect,f,d in sources)
    source = math.fsum(rect.area*f*d/1000 for rect,f,d in sources)
    delta = abs(total-common)
    return rows, dict(source_total_m3=source, source_common_uniform_m3=common,
                      target_total_m3=total, relative_closure=delta/common if common else None,
                      absolute_closure_m3=delta, nearest_total_m3=math.fsum(r["nearest_m3"] for r in rows),
                      target_wet_m2=math.fsum(r["wet_m2"] for r in rows),
                      truth_total_m3=None)


def region_bounds(case, indices):
    """Volume envelope for a union of whole target cells, with shared source constraints."""
    targets, _ = geometry(case["target"])
    by_index = {(row,col):rect for row,col,rect in targets}
    if not isinstance(indices,list) or not indices:
        raise ValueError("region needs a nonempty list of [row,col] pairs")
    selected = []
    seen = set()
    for index in indices:
        if not isinstance(index,list) or len(index)!=2 or any(type(i)!=int for i in index):
            raise ValueError("region indices must be integer [row,col] pairs")
        key = tuple(index)
        if key not in by_index or key in seen:
            raise ValueError(f"unknown or duplicate region index {index}")
        seen.add(key)
        selected.append(by_index[key])
    lower, uniform, upper = [], [], []
    for source, fraction, depth in source_cells(case["source"]):
        overlap = min(source.area, math.fsum(piece.area for rect in selected
                                             for piece in source.overlaps(rect)))
        lo, hi = support_bounds(source.area, fraction, overlap)
        lower.append(lo*depth/1000)
        uniform.append(fraction*overlap*depth/1000)
        upper.append(hi*depth/1000)
    return dict(indices=indices,lower_m3=math.fsum(lower),uniform_m3=math.fsum(uniform),
                upper_m3=math.fsum(upper))


def save_rows(path, rows):
    with path.open("w",newline="",encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_json(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="JSON with source and target grids")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--region", type=Path, help="JSON list of [row,col] pairs for a joint volume bound")
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"))
        rows, summary = remap(case)
        if args.region:
            summary["region"] = region_bounds(case, json.loads(args.region.read_text(encoding="utf-8")))
        args.out.mkdir(parents=True,exist_ok=True)
        save_rows(args.out/"cells.csv",rows)
        save_json(args.out/"budget.json",summary)
    except (ValueError,KeyError,TypeError,OSError) as e:
        parser.exit(2,f"Invalid case or output: {e}\n")
    print(json.dumps(summary,ensure_ascii=False,allow_nan=False))

if __name__ == "__main__":
    main()
