"""Reproduce the two registered experiments, controls and figure offline."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import platform
import sys

from qr_lab import EPS, METHODS, Breakdown, arithmetic, factor, lauchli, measure
from plot import render

FIELDS = ("grid", "n", "precision", "k", "mu", "kappa", "method", "status", "projections",
          "orth_fro", "orth_max", "rel_residual", "worst_i", "worst_j", "worst_dot")


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def write_csv(path, rows, fields=FIELDS):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run_cell(cols, method, precision):
    try:
        q, r, count = factor(cols, method, precision)
    except Breakdown as error:
        return {"status": str(error), "projections": error.projections}, []
    metrics, gram = measure(cols, q, r)
    return dict(status="ok", projections=count, **metrics), gram


def controls():
    n, mu = 8, 2**-26
    identity = [[float(i == j) for i in range(n)] for j in range(n)]
    original = lauchli(n, mu)
    samples = {"identity": identity, "natural": original, "reversed": original[::-1],
               "rank_one_mu_zero": lauchli(n, 0.0)}
    return {name: {m: run_cell(a, m, "binary64")[0] for m in METHODS}
            for name, a in samples.items()}


def grouped(rows, **filters):
    selected = [r for r in rows if all(r[k] == v for k, v in filters.items())]
    groups = {}
    for r in selected:
        groups.setdefault(r["k"], {})[r["method"]] = r
    return sorted(groups.items())


def summarize(rows):
    first, exhibits = {}, {}
    for n in (4, 8, 16):
        checks = grouped(rows, grid="binary", n=n)
        first[n] = None
        for k, group in checks:
            one, two = group["CGS"], group["CGS2"]
            if (one["status"] == two["status"] == "ok" and one["orth_max"] > 1e-3
                    and one["rel_residual"] < 1e-12 and two["orth_max"] < 1e-12):
                first[n] = group
                break
        if n == 8:
            exhibits = {k: vals for k, vals in checks if k in (26, 28)}
    extra = {}
    for p, eps in EPS.items():
        groups = grouped(rows, grid="decimal", precision=p)
        hits = [k for k, g in groups if g["CGS"]["status"] == "ok" and g["CGS"]["orth_fro"] >= 0.1]
        h1 = [k for k, g in groups if all(g[m]["status"] == "ok" for m in ("CGS","CGS2","Householder"))
              and g["CGS"]["orth_fro"] >= 0.1 and g["CGS"]["rel_residual"] <= 50*eps
              and max(g[m]["orth_fro"] for m in ("CGS2","Householder")) < 1200*eps]
        extra[p] = {"first_orth_fro_at_least_0.1": hits[0] if hits else None, "H1_witness_k": h1}
    k32, k64 = (extra[p]["first_orth_fro_at_least_0.1"] for p in ("binary32","binary64"))
    return dict(rows=len(rows), failures=[r for r in rows if r['status'] != "ok"],
                binary_first_by_n=first, binary_n8_selected=exhibits, decimal=extra,
                H1=all(v["H1_witness_k"] for v in extra.values()),
                H2=k32 is not None and k64 is not None and k64-k32 >= 2)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    gram_csv = io.StringIO(newline="")
    gram_writer = csv.writer(gram_csv, lineterminator="\n")
    gram_writer.writerow(["grid","n","precision","k","method","i","j","inner_product"])
    for grid, radix, ns, precisions, exponents in (
        ("binary", 2, (4,8,16), ("binary64",), range(55)),
        ("decimal", 10, (12,), tuple(EPS), range(15)),
    ):
        for n in ns:
            for p in precisions:
                for k in exponents:
                    mu = arithmetic(p)(float(radix**-k))
                    cols = lauchli(n, mu)
                    for m in METHODS:
                        result, gram = run_cell(cols, m, p)
                        meta = dict(grid=grid,n=n,precision=p,k=k,mu=mu,
                                    kappa=math.hypot(math.sqrt(n),mu)/mu,method=m)
                        rows.append(meta | result)
                        gram_writer.writerows((grid,n,p,k,m,i,j,val) for i,j,val in gram)
    write_csv(out/"measurements.csv", rows)
    (out/"gram.csv.gz").write_bytes(gzip.compress(gram_csv.getvalue().encode(),mtime=0))
    result = summarize(rows)
    write_json(out/"summary.json", result)
    for n, group in result["binary_first_by_n"].items():
        if group:
            mu = group["CGS"]["mu"]
            a = lauchli(n, mu)
            factors = {}
            for m in METHODS:
                q, r, _ = factor(a, m, "binary64")
                factors[m] = {"Q_columns": q, "R_columns": r, "metrics": group[m]}
            write_json(out/f"witness-n{n}.json", dict(matrix_columns=a, factors=factors))
    write_json(out/"controls.json", controls())
    write_json(out/"environment.json", dict(python=platform.python_version(),
               implementation=platform.python_implementation(), architecture=platform.machine(),
               os=platform.system(), mantissa=sys.float_info.mant_dig, dependencies="standard library"))
    render(rows, out/"orthogonality.svg")
    print(f"{len(rows)} measurements | {len(result['failures'])} solver breakdowns | "
          f"H1={result['H1']} H2={result['H2']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    run(parser.parse_args().out)
