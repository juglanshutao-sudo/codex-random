"""Exploratory translation sweep, with an independent 90-digit analytical oracle."""
import argparse
import csv
import json
import math
from decimal import Decimal as D, localcontext
from pathlib import Path
from median import Cloud, solve


def forward_error(offset):
    dx = D(2)-D.from_float(offset)
    value = (D.from_float(offset)+2*(dx*dx+1).sqrt())/3
    optimum = (D(2)+D(3).sqrt())/3
    return float((value-optimum)/2)


def experiment(folder):
    folder.mkdir(parents=True, exist_ok=True)
    records = []
    with localcontext() as ctx:
        ctx.prec = 90
        for tx, ty in [(0,0),(10**9,0),(10**12,0),(10**14,10**14),(10**15,0)]:
            c = Cloud(dict(points=[[tx,ty,1],[tx+2,ty-1,1],[tx+2,ty+1,1]]))
            for method in ("modified","smooth"):
                s, rows = solve(c, method, audit=True)
                f = s["final"]
                a = s["audit"]
                world_dx = f["x"]-tx
                records.append(dict(tx=tx, ty=ty, method=method, ulp_x=math.ulp(f["x"]),
                    first_step_x=rows[1]["offset_x"], local_dx=f["offset_x"], world_dx=world_dx,
                    first_local_cut=s["first_certificate"], first_world_cut=s["first_world_certificate"],
                    world_rounding_distance=f["world_rounding_distance"],
                    local_error_over_scale=forward_error(f["offset_x"]),
                    world_error_over_scale=forward_error(world_dx),
                    local_gap_bound=a["split"]["gap_over_scale"],
                    world_own_cut_bound=a["world"]["own_cut_gap_over_scale"],
                    world_shared_bound=a["world"]["gap_over_scale"],
                    world_certified=a["world"]["certified"]))
    with (folder/"conditioning.csv").open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    for r in records:
        assert 0 <= r["local_error_over_scale"] <= r["local_gap_bound"]
        assert 0 <= r["world_error_over_scale"] <= r["world_shared_bound"]
    # This extra witness begins with exact integer input; converting to binary64
    # merges the two right-hand sites in y before any solver iteration.
    origin = 10**16
    requested = [[origin,origin,1],[origin+2,origin-1,1],[origin+2,origin+1,1]]
    decoded = Cloud(dict(points=requested))
    summary, _ = solve(decoded, audit=True)
    f = summary["final"]
    witness = dict(requested_integer_rows=requested, parsed_binary64_rows=decoded.original_rows,
                   requested_distinct_sites=len(set((x,y) for x,y,w in requested)),
                   parsed_distinct_sites=len(set((x,y) for x,y,w in decoded.original_rows)),
                   parsed_ulp_y=math.ulp(float(origin)),
                   intended_triangle_optimum_offset_x=2-1/math.sqrt(3),
                   parsed_collinear_optimum_offset_x=2, computed_offset_x=f["offset_x"],
                   parsed_geometry_world_audit=summary["audit"]["world"])
    (folder/"input-precision.json").write_text(json.dumps(witness,indent=2)+"\n")
    print(json.dumps(dict(tested=len(records), verified_intervals=len(records)*2,
          local_first_cut=sorted(set(r["first_local_cut"] for r in records)),
          world_certified_terminals=sum(r["world_certified"] for r in records)),indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).parent/"evidence")
    experiment(parser.parse_args().out)
