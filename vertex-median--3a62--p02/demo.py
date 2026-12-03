"""Rebuild the deterministic study and report prespecified outcomes."""
import argparse
import csv
import json
from collections import defaultdict
from math import hypot, sqrt
from pathlib import Path
from median import Cloud, solve


def cases():
    for a in [1.0, 1.75, 1.80, 3.0]:
        for size in [1e-6, 1.0, 1e6]:
            xstar = max(0, 2 - a/sqrt(4-a*a)) if a < 2 else 0
            yield dict(id=f"tri-{a:g}-{size:g}", family="triangle", parameter=a, scale_factor=size,
                       points=[[0,0,a],[2*size,-size,1],[2*size,size,1]],
                       start=[0,0], optimum=[size*xstar,0])
    for h in [1.0, 0.1, 0.001]:
        yield dict(id=f"thin-{h:g}", family="thin", parameter=h, scale_factor=1.0,
                   points=[[2,0,1],[-2,0,1],[1,h,1],[-1,-h,1]],
                   start=[1,h], optimum=[0,0])


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def experiment(destination):
    destination.mkdir(parents=True, exist_ok=True)
    inputs = list(cases())
    outcomes, checkpoints, violations = [], [], []
    errors_by_scale = defaultdict(list)
    for case in inputs:
        cloud = Cloud(case)
        sx, sy = case["optimum"]
        opt = sum(w*hypot(x-sx,y-sy) for x,y,w in cloud.sites)
        for method, eps in [("modified",1e-4)] + [("smooth",e) for e in (1e-2,1e-4,1e-6)]:
            r, path = solve(cloud, method, eps)
            key = dict(case=case["id"], method=method, epsilon=r["epsilon_over_scale"])
            for row in path:
                if row["lower"]-opt > 2e-14*cloud.unit or opt-row["objective"] > 2e-14*cloud.unit:
                    violations.append((case["id"],method,row["step"]))
            f = r["final"]
            err = (f["objective"]-opt)/cloud.unit
            row = dict(**key, step=f["step"], termination=r["termination"], first_cert=r["first_certificate"],
                       first_native=r["first_native"], x=f["x"], y=f["y"], optimum_value=opt,
                       objective=f["objective"], lower=f["lower"], error_over_scale=err,
                       gap_over_scale=f["gap_over_scale"], residual=f["residual"],
                       native_residual=f["native_residual"], position_error_over_scale=hypot(f["x"]-sx,f["y"]-sy)/cloud.unit)
            outcomes.append(row)
            for k in (0,1,8,64,256):
                if k > len(path)-1 and r["termination"] not in ("fixed_point", "numerical_stall"):
                    continue
                checkpoints.append(dict(**key, budget_checkpoint=k, **path[min(k,len(path)-1)]))
            if case["family"]=="triangle":
                errors_by_scale[(case["parameter"], method, eps)].append(err)
    scatter = max(max(v)-min(v) for v in errors_by_scale.values())
    clean_vertex = all(o["step"] == 0 and o["residual"] == 0 for o in outcomes
                       if o["method"]=="modified" and o["case"].startswith(("tri-1.8-", "tri-3-")))
    light_move = all(o["x"] > 0 for o in outcomes if o["method"]=="modified" and
                     o["case"].startswith(("tri-1-", "tri-1.75-")))
    thin = [o["case"] for o in outcomes if o["case"].startswith("thin") and
            o["error_over_scale"] < 1e-6 and o["position_error_over_scale"] > .01]
    checks = dict(designs=len(inputs), comparisons=len(outcomes), interval_violations=violations,
                  all_heavy_vertex_fixed=clean_vertex, all_light_vertex_escape=light_move,
                  max_normalized_error_scale_spread=scatter, scale_test_pass=scatter < 1e-12,
                  flat_valley_witnesses=sorted(set(thin)),
                  modified_budget_misses=sum(o["first_cert"] is None for o in outcomes if o["method"]=="modified"),
                  smooth_budget_misses=sum(o["first_cert"] is None for o in outcomes if o["method"]=="smooth"))
    (destination/"cases.json").write_text(json.dumps(inputs, indent=2)+"\n")
    write_csv(destination/"outcomes.csv", outcomes)
    write_csv(destination/"checkpoints.csv", checkpoints)
    (destination/"checks.json").write_text(json.dumps(checks, indent=2)+"\n")
    print(json.dumps(checks,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent/"evidence")
    experiment(parser.parse_args().out)
