"""Replay the frozen Winding Fill Census trial and output one self-contained JSON report."""
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random

from geometry import analyze, read_contours, winding_at

HERE = Path(__file__).resolve().parent
FAMILIES = (("single6",(6,)),("single9",(9,)),("compound5x2",(5,5)))
OFFSET = F(11,29), F(17,31)


def cases():
    def example(name):
        return json.loads((HERE/"examples"/(name+".json")).read_text())["contours"]
    nested = example("nested")
    unit = [[0,0],[1,0],[1,1],[0,1]]
    curated = {
        "nested-same":nested,
        "nested-reversed-inner":[nested[0],nested[1][::-1]],
        "double-circuit":[unit*2],
        "bow-tie":example("bow-tie"),
        "disjoint":[unit,[[x+2,y] for x,y in unit]],
        "touch":[unit,[[x+1,y] for x,y in unit]],
        "retraced-spur":[[[0,0],[2,0],[2,2],[1,2],[1,3],[1,2],[0,2]]],
        "star":example("star"),
    }
    for key,raw in curated.items():
        yield key, "curated", raw
    rng = Random(41004)
    for family,sizes in FAMILIES:
        for i in range(1,17):
            raw = [[[rng.randint(-6,6),rng.randint(-6,6)] for _ in range(n)] for n in sizes]
            yield f"{family}-{i:02d}", family, raw


def sample_grid(contours, size):
    xs,ys = zip(*(p for contour in contours for p in contour))
    dx,dy = max(xs)-min(xs), max(ys)-min(ys)
    xmin,ymin = min(xs),min(ys)
    hits = boundary = 0
    for j in range(size):
        y = ymin + (j+OFFSET[1])*dy/size
        for i in range(size):
            x = xmin + (i+OFFSET[0])*dx/size
            winding = winding_at(contours,(x,y))
            if winding is None:
                boundary += 1
            elif winding and winding%2==0:
                hits += 1
    return dict(hits=hits,boundary_hits=boundary,area=str(dx*dy*hits/(size*size)),
                box_area=str(dx*dy))


def run():
    rows = []
    checked = 0
    for name,family,raw in cases():
        contours = read_contours({"contours":raw})
        exact = analyze(contours,True)
        bands = exact.pop("bands")
        for band in bands:
            p = tuple(map(F,band["point"]))
            if winding_at(contours,p) != band["winding"]:
                raise ArithmeticError(f"{name}: independent ray disagrees at {p}")
        checked += len(bands)
        opposite = analyze([path[::-1] for path in contours])
        reflected = {str(-int(k)):a for k,a in exact["area_by_winding"].items()}
        reversal_ok = opposite["area_by_winding"] == reflected and all(
            opposite[key]==exact[key] for key in ("evenodd_area","nonzero_area"))
        row = dict(case=name,family=family,contours=raw,exact=exact,
                   reversed_histogram=opposite["area_by_winding"],reversal_ok=reversal_ok)
        if family != "curated":
            for size in (6,12):
                grid = sample_grid(contours,size)
                error = abs(F(grid["area"])-F(exact["disagreement_area"]))
                box = F(grid["box_area"])
                grid["absolute_error_box_fraction"] = str(error/box) if box else "0"
                row[f"grid_{size}"] = grid
            delta = F(row["grid_12"]["absolute_error_box_fraction"]) - F(row["grid_6"]["absolute_error_box_fraction"])
            row["error_change"] = str(delta)
        rows.append(row)
    by_name = {row["case"]:row for row in rows}
    subsample = [row for row in rows if "grid_12" in row]
    changes = [F(row["error_change"]) for row in subsample]
    classes = Counter("worse" if d>0 else "better" if d<0 else "tie" for d in changes)
    worst = max(subsample, key=lambda row:F(row["error_change"]))
    failed = [row["case"] for row in rows if not row["reversal_ok"]]
    nested = [by_name[key]["exact"]["disagreement_area"] for key in ("nested-same","nested-reversed-inner")]
    return dict(seed=41004, offset=list(map(str,OFFSET)), cases=len(rows),
                checked_band_points=checked,
                H1=dict(supported=nested==["4","0"],disagreements=nested),
                H2=dict(supported=not failed,failed_cases=failed),
                H3=dict(supported=classes["worse"]==0,
                        counts={k:classes[k] for k in ("better","tie","worse")},
                        largest_error_increase_case=worst["case"],
                        largest_error_change=worst["error_change"]),
                results=rows)


if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
