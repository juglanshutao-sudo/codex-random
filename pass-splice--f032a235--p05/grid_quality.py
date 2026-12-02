"""Exact regular-grid candidates and a diagnostic for every input record."""
from collections import Counter
import csv
from dataclasses import dataclass
from fractions import Fraction
import json

from las_data import depth_scale, display


@dataclass(frozen=True)
class Fit:
    nearest: Fraction
    other: Fraction
    first: Fraction
    last: Fraction
    count: int


def grid_fit(depth, grid):
    origin, step, tolerance = grid
    low = origin + ((depth-origin)//step)*step
    if low == depth:
        nearest, other = low, low-step
    elif depth-low <= low+step-depth:
        nearest, other = low, low+step
    else:
        nearest, other = low+step, low
    # The closed tolerance interval may include many marks. Count without
    # materializing a range proportional to tolerance / step.
    left = -((origin-depth+tolerance)//step)
    right = (depth+tolerance-origin)//step
    return Fit(nearest, other, origin+left*step, origin+right*step, max(0,right-left+1))


def analyse(cfg, logs, grid, directory):
    summary = {"depth_unit": cfg["depth_unit"], "grid":cfg["grid"], "mergeable":True, "sources":{}}
    with (directory/"grid.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["source","line","raw_depth","depth_unit","measured_depth","nearest","shift",
                         "second_nearest","second_distance","candidate_count","first_candidate","last_candidate",
                         "records_on_mark","status"])
        for source, log in logs.items():
            scale = depth_scale(log.curves[0].unit)/depth_scale(cfg["depth_unit"])
            fits = [(r,r.depth*scale,grid_fit(r.depth*scale,grid)) for r in log.records]
            occupied = Counter(f.nearest for _,_,f in fits if f.count == 1)
            counts = Counter()
            max_shift = Fraction(0)
            for record,depth,fit in fits:
                shift = fit.nearest-depth
                max_shift = max(max_shift,abs(shift))
                occupancy = occupied[fit.nearest] if fit.count == 1 else 0
                if fit.count == 0:
                    status = "off_grid"
                elif fit.count > 1:
                    status = "ambiguous"
                elif occupancy > 1:
                    status = "collision"
                else:
                    status = "shifted" if shift else "exact"
                counts[status] += 1
                writer.writerow([source,record.first,record.raw[0],log.curves[0].unit,display(depth),
                                 display(fit.nearest),display(shift),display(fit.other),display(abs(fit.other-depth)),
                                 fit.count,display(fit.first) if fit.count else "",display(fit.last) if fit.count else "",
                                 occupancy,status])
            summary["sources"][source] = {"file":cfg["sources"][source]["file"],"sha256":log.checksum,
                                          "rows":len(fits),"max_abs_nearest_shift":display(max_shift),
                                          "states":dict(sorted(counts.items()))}
            if any(counts[s] for s in ("off_grid","ambiguous","collision")):
                summary["mergeable"] = False
    (directory/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return summary
