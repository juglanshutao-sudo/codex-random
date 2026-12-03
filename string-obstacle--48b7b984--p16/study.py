"""Rebuild the pre-registered grid, paired load sweep and controls."""
import argparse
import csv
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

from string_lab import Case, diagnostics, enumerate_sets, envelope, solve

STIFFNESS = {"uniform": [1,1,1,1], "graded": [1,4,"1/2",2]}
SHAPES = {"uniform": (1,1,1), "center": (0,1,0)}
HEIGHTS = (-1,0,"1/2",1)
LEVELS = (Q(0),Q(1,2),Q(2))


def pack(values):
    return " ".join(map(str,values))


def row(case_id, stiffness, shape, level, heights):
    c = Case.parse(dict(ends=[0,0],k=STIFFNESS[stiffness],p=[str(level*v) for v in SHAPES[shape]],h=list(heights)))
    s = solve(c)
    actual, clip = s["envelope"], s["clip"]
    oracle = enumerate_sets(c)
    discrepancy = max(abs(u-v) for u,v in zip(actual["u"],oracle["u"]))
    if not actual["kkt"] or discrepancy or actual["r"]!=oracle["r"]:
        raise ArithmeticError(f"{case_id}: envelope falsified; oracle={oracle}, solution={s}")
    out = dict(id=case_id,stiffness=stiffness,shape=shape,level=level,k=pack(c.k),p=pack(c.p),h=pack(c.h),
               free_u=pack(s["free"]),oracle_u=pack(oracle["u"]),oracle_r=pack(oracle["r"]),
               oracle_masks=pack(oracle["certifying_masks"]),oracle_error=discrepancy)
    for name, method in (("envelope",actual),("clip",clip)):
        for key in ("u","r","gap","state"):
            out[f"{name}_{key}"] = pack(method[key])
        for key in ("energy","penetration","negative_reaction","max_gap_times_reaction","kkt"):
            out[f"{name}_{key}"] = method[key]
    out["excess_energy"] = clip["energy"]-actual["energy"]
    return out


def write_csv(path, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def controls():
    data = {}
    for name, heights, loads, expect in [
        ("clear", [-5,-5,-5], [1,1,1], ["clear"]*3),
        ("bearing", [0,0,0], [1,1,1], ["bearing"]*3),
        ("collinear", [1,"2/3",-1], [0,0,0], ["bearing","touch","clear"]),
    ]:
        c = Case.parse(dict(ends=[0,0],k=[1]*4,p=loads,h=heights))
        s = solve(c)
        ref = enumerate_sets(c)
        assert s["envelope"]["state"]==expect and s["envelope"]["u"]==ref["u"]
        data[name] = dict(h=heights,p=loads,result=s["envelope"],oracle=ref)
    c = Case.parse(dict(ends=[0,0],k=STIFFNESS["graded"],p=[0,0,0],h=[1,0,0]))
    s = solve(c)
    # Numerical ablation: ONLY substitute node number for cumulative compliance.
    _, wrong = envelope(list(range(5)),[Q(0),*c.h,Q(0)])
    alternative = diagnostics(c,wrong)
    assert not alternative["kkt"] and s["envelope"]["kkt"]
    data["coordinate_ablation"] = dict(k=c.k,h=c.h,p=c.p,correct=s["envelope"],index=alternative,
                                        oracle=enumerate_sets(c))
    return data


def stats(rows):
    def extreme(field):
        val = max(r[field] for r in rows)
        return dict(value=val,first_case=next(r["id"] for r in rows if r[field]==val))
    return dict(cases=len(rows),distinct_inputs=len({(r["k"],r["h"],r["p"]) for r in rows}),
                envelope_pass=sum(r["envelope_kkt"] for r in rows),
                clip_pass=sum(r["clip_kkt"] for r in rows),
                oracle_max_error=extreme("oracle_error"),max_negative_reaction=extreme("clip_negative_reaction"),
                max_gap_times_reaction=extreme("clip_max_gap_times_reaction"),max_excess_energy=extreme("excess_energy"),
                max_penetration=extreme("clip_penetration"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    grid = []
    for stiffness, shape, level in product(STIFFNESS,SHAPES,LEVELS):
        for heights in product(HEIGHTS,repeat=3):
            grid.append(row(f"G{len(grid)+1:04}",stiffness,shape,level,heights))
    load = [row(f"L{i:02}","uniform","uniform",Q(i,8),[1,0,0]) for i in range(17)]
    write_csv(out/"grid.csv",grid)
    write_csv(out/"loads.csv",load)
    summary = stats(grid)
    summary["groups"] = []
    for k,shape,level in product(STIFFNESS,SHAPES,LEVELS):
        part = [r for r in grid if (r["stiffness"],r["shape"],r["level"])==(k,shape,level)]
        summary["groups"].append(dict(stiffness=k,shape=shape,level=str(level),**stats(part)))
    for file, data in (("summary.json",summary),("controls.json",controls())):
        (out/file).write_text(json.dumps(data,default=str,indent=2)+"\n",encoding="utf-8")
    print(f"{len(grid)} grid cases, {len(load)} load levels, {summary['clip_pass']} clipped KKT passes.")


if __name__ == "__main__":
    main()
