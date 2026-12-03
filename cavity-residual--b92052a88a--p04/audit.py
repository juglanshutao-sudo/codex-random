"""Audit an exported run using only the standard library and the original F, rho, E."""
import argparse
import csv
import json
from fractions import Fraction as Q
from pathlib import Path


def binary(value):
    return Q.from_float(float(value))


def audit(folder):
    data = json.loads((folder/"case.json").read_text())
    summary = json.loads((folder/"summary.json").read_text())
    F = [[binary(v) for v in row] for row in data["F"]]
    rho = list(map(binary, data["rho"]))
    emission = list(map(binary, data["emission"]))
    target = binary(summary["target"])
    q = max(r*sum(row) for r, row in zip(rho, F))
    assert q == Q(summary["q_exact"]) and q < 1

    def residual(x):
        irradiation = [sum(v*z for v,z in zip(row,x)) for row in F]
        return max(abs(e+r*h-z) for e,r,h,z in zip(emission,rho,irradiation,x))

    ref = summary["reference_exact"]
    reference = list(map(Q, ref)) if ref is not None else list(map(binary,summary["reference"]))
    radius = residual(reference)/(1-q)
    if ref is not None:
        assert radius == 0, "archived exact reference fails original model"
    assert binary(summary["reference_radius"]) >= radius
    checks = {"plain": [], "anderson": []}
    with (folder/"trace.csv").open() as f:
        for row in csv.DictReader(f):
            x = list(map(binary, json.loads(row["J"])))
            r = residual(x)
            bound = r/(1-q)
            d = max(abs(a-b) for a,b in zip(reference,x))
            lo = max(0,d-radius)
            hi = min(bound,d+radius)
            assert Q(row["residual_exact"]) == r and float(row["residual_inf"]) == float(r)
            assert binary(row["bound_inf"]) >= bound
            assert binary(row["error_lower"]) <= lo <= hi <= binary(row["error_upper"])
            if radius:
                assert row["error_inf"] == ""
            else:
                assert float(row["error_inf"]) == float(d)
            truth = "hit" if hi<=target else "miss" if lo>target else "undetermined"
            assert row["true_decision"] == truth
            assert row["bound_hit"] == str(bound<=target) and row["residual_hit"] == str(r<=target)
            hist = checks[row["method"]]
            assert int(row["products"]) == len(hist)+1
            hist.append((truth,bound<=target,r<=target))
    for method, hist in checks.items():
        assert len(hist) == summary["budget"]
        metrics = summary["methods"][method]
        first_possible = next(((i,t) for i,(t,_,_) in enumerate(hist,1) if t!="miss"), (None,"budget_exhausted"))
        assert metrics["first_true_status"] == first_possible[1]
        assert metrics["first_true"] == (first_possible[0] if first_possible[1]=="hit" else None)
        assert metrics["first_certified_hit"] == next((i for i,v in enumerate(hist,1) if v[0]=="hit"),None)
        for field, pos in (("first_bound",1),("first_residual",2)):
            assert metrics[field] == next((i for i,v in enumerate(hist,1) if v[pos]),None)
    return sum(map(len,checks.values()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    print(f"PASS: independently certified {audit(args.folder)} states")
