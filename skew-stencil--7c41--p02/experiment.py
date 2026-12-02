"""Reproduce the three preregistered convergence tests and scale/skew stress cases."""
import csv
import json
import math
import platform
from fractions import Fraction
from pathlib import Path

import mpmath as mp

from stencil import apply_weights, weights
from controls import polynomial_controls, noise_control, write_csv


CASES = {"exp": (math.exp, mp.exp, mp.exp),
         "sin": (math.sin, mp.sin, mp.cos),
         "log1p": (math.log1p, mp.log1p, lambda x: 1/(1+x))}
SKEWS = ((1, 2), (1, 1), (1, 0.125), (1, 0.001))
TARGET = 0.5


def as_mp(q):
    return mp.mpf(q.numerator) / q.denominator


def slope(pairs):
    xs, ys = zip(*[(math.log(h), math.log(err)) for h, err in pairs])
    xm, ym = sum(xs)/len(xs), sum(ys)/len(ys)
    return sum((x-xm)*(y-ym) for x, y in zip(xs, ys)) / sum((x-xm)**2 for x in xs)


def rows():
    for a, b in SKEWS:
        for j in (*range(4, 36), 44, 48, 50, 51, 52, 53, 54, 55):
            h = 2.0**-j
            nodes = [TARGET-a*h, TARGET, TARGET+b*h]
            for name, (fn, fn_mp, derivative) in CASES.items():
                for method in ("quadratic", "chord"):
                    row = dict(function=name, method=method, left=a, right=b, j=j, h=h,
                               x0=nodes[0], x1=nodes[1], x2=nodes[2],
                               distinct_nodes=len(set(nodes)))
                    if ((method == "quadratic" and row["distinct_nodes"] < 3)
                        or (method == "chord" and nodes[0] == nodes[2])):
                        yield dict(row, status="collapsed")
                        continue
                    if method == "quadratic":
                        w = weights(nodes, TARGET)
                    else:
                        reciprocal = 1 / (Fraction(nodes[2]) - Fraction(nodes[0]))
                        w = [-reciprocal, Fraction(0), reciprocal]
                    y = [fn(x) for x in nodes]
                    wmp = [as_mp(q) for q in w]
                    analytic = derivative(mp.mpf(TARGET))
                    real_stencil = mp.fsum(q * fn_mp(mp.mpf(x)) for q, x in zip(wmp, nodes))
                    stored_stencil = mp.fsum(q * mp.mpf(v) for q, v in zip(wmp, y))
                    estimate = apply_weights(w, y)
                    total_error = mp.mpf(estimate) - analytic
                    yield dict(row, status="ok", used=sum(q != 0 for q in w), **{
                        "w0": float(w[0]), "w1": float(w[1]), "w2": float(w[2]),
                        "estimate": estimate, "reference": float(analytic),
                        "total_abs_error": float(abs(total_error)),
                        "truncation_signed": float(real_stencil - analytic),
                        "sample_rounding_signed": float(stored_stencil - real_stencil),
                        "evaluation_signed": float(mp.mpf(estimate) - stored_stencil),
                        "total_signed": float(total_error), "l1_gain": float(sum(map(abs,w))),
                    })


def run(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with mp.workdps(100):
        data = list(rows())
    with (out / "trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    write_csv(out / "curvature-control.csv", polynomial_controls())
    write_csv(out / "noise-witness.csv", noise_control(data, Fraction(1, 2**30)))
    primary = [r for r in data if (r["left"], r["right"]) == (1,2) and 4 <= r["j"] <= 8]
    fit = {}
    for name in CASES:
        fit[name] = {}
        for method in ("quadratic", "chord"):
            subset = [(r["h"], r["total_abs_error"]) for r in primary
                      if r["function"] == name and r["method"] == method]
            fit[name][method] = slope(subset)
    passed = all(f["quadratic"] >= 1.8 and f["chord"] <= 1.2 for f in fit.values())
    result = dict(environment={"python": platform.python_version(), "mpmath": mp.__version__},
                  hypotheses={"min_quadratic": 1.8, "max_chord": 1.2}, slopes=fit,
                  primary_result="supported in the registered interval" if passed else "not supported across all functions",
                  counts={"total": len(data), "collapsed":sum(r["status"]=="collapsed" for r in data)},
                  config={"x":TARGET, "skews":SKEWS, "primary_j":[4,5,6,7,8],"oracle_dps":100})
    (out / "summary.json").write_text(json.dumps(result, indent=2)+"\n")
    return result
