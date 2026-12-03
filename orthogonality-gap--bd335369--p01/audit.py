"""Audit the registered grid, exported Gram entries and rational counterexamples."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree

from qr_lab import METHODS, arithmetic, factor, lauchli


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def grid_key(row):
    return row["grid"], int(row["n"]), row["precision"], int(row["k"]), row["method"]


def check_number(actual, expected, label):
    require(math.isclose(float(actual), float(expected), rel_tol=2e-14),
            f"{label}: found {actual}, expected {expected}")


def inspect_gram(row, entries):
    grid, n, precision, k, method = key = grid_key(row)
    mu = arithmetic(precision)((2 if grid == "binary" else 10)**-k)
    require(float(row["mu"]) == mu and row["status"] == "ok", f"{key}: input/status mismatch")
    check_number(row["kappa"], math.hypot(math.sqrt(n),mu)/mu, (key,"kappa"))
    q, _, count = factor(lauchli(n,mu), method, precision)
    require(row["projections"] == ("" if count is None else str(count)),
            f"{key}: incorrect projection count")
    require(len(entries) == n*(n+1)//2, f"{key}: incomplete upper triangle")
    coordinates = [(i,j) for j in range(1,n+1) for i in range(1,j+1)]
    with localcontext() as ctx:
        ctx.prec = 75
        q = [[Decimal.from_float(x) for x in col] for col in q]
        errors = {}
        for i,j in coordinates:
            value = entries[i,j]
            replay = sum(x*y for x,y in zip(q[i-1],q[j-1]))
            require(value == Decimal(format(replay,'.64g')), f"{key}: wrong Gram entry ({i},{j})")
            errors[i,j] = value - int(i == j)
        worst = max((p for p in coordinates if p[0] != p[1]), key=lambda p: abs(errors[p]))
        require(worst == (int(row["worst_i"]),int(row["worst_j"])), f"{key}: wrong worst pair")
        check_number(row["worst_dot"], entries[worst], (key,"worst_dot"))
        check_number(row["orth_max"], max(map(abs,errors.values())), (key,"orth_max"))
        squared = sum(e*e*(1 if i==j else 2) for (i,j),e in errors.items())
        check_number(row["orth_fro"], squared.sqrt(), (key,"orth_fro"))


def inspect_witness(path, first, rows):
    sample = json.loads(path.read_text())
    n, k = first
    a = [[Fraction(x) for x in c] for c in sample["matrix_columns"]]
    require(a == lauchli(n, 2.**-k), f"{path.name}: wrong witness input")
    energy = sum(x*x for c in a for x in c)
    require(set(sample["factors"]) == set(METHODS), f"{path.name}: method set")
    for method, record in sample["factors"].items():
        row = rows["binary", n, "binary64", k, method]
        metrics = record["metrics"]
        for name, value in row.items():
            serialized = "" if metrics[name] is None else str(metrics[name])
            require(value == serialized, f"{path.name}/{method}: mismatched witness field {name}")
        q, r = ([[Fraction(x) for x in c] for c in record[field]] for field in ("Q_columns","R_columns"))
        errors = [sum(x*y for x,y in zip(ci,cj)) - int(i==j)
                  for j,cj in enumerate(q) for i,ci in enumerate(q)]
        residual = sum((x-sum(q[l][i]*r[j][l] for l in range(n)))**2
                       for j,col in enumerate(a) for i,x in enumerate(col))
        check_number(row["orth_max"], max(map(abs,errors)), (path.name,method,"orth_max"))
        check_number(row["orth_fro"], math.sqrt(sum(x*x for x in errors)), (path.name,method,"orth_fro"))
        check_number(row["rel_residual"], math.sqrt(residual/energy), (path.name,method,"rel_residual"))


def main(out):
    with (out/"measurements.csv").open(newline="") as f:
        raw = list(csv.DictReader(f))
    rows = {grid_key(r):r for r in raw}
    expected = {(g,n,p,k,m) for g,ns,ps,ks in (
        ("binary",(4,8,16),("binary64",),range(55)),("decimal",(12,),("binary64","binary32"),range(15)))
                for n in ns for p in ps for k in ks for m in METHODS}
    require(len(raw)==len(rows) and rows.keys()==expected, "unexpected or duplicate registered cells")
    cells = defaultdict(dict)
    with gzip.open(out/"gram.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            key = grid_key(r)
            i, j = int(r["i"]), int(r["j"])
            require(key in rows and 1 <= i <= j <= key[1], f"unexpected Gram coordinate {key} ({i},{j})")
            require((i,j) not in cells[key], f"{key}: duplicate Gram coordinate ({i},{j})")
            cells[key][i,j] = Decimal(r["inner_product"])
    for key, row in rows.items():
        inspect_gram(row,cells[key])
    for n in (4,8,16):
        candidates = [k for k in range(55)
                      if float(rows["binary",n,"binary64",k,"CGS"]["orth_max"]) > 1e-3
                      and float(rows["binary",n,"binary64",k,"CGS"]["rel_residual"]) < 1e-12
                      and float(rows["binary",n,"binary64",k,"CGS2"]["orth_max"]) < 1e-12]
        require(candidates, f"missing witness for n={n}")
        inspect_witness(out/f"witness-n{n}.json", (n,min(candidates)), rows)
    ctrl = json.loads((out/"controls.json").read_text())
    require(all(c["orth_max"] == c["rel_residual"] == 0 for c in ctrl["identity"].values()),"identity")
    require(ctrl["rank_one_mu_zero"]["CGS"]["status"] == "zero norm at column 2","rank-one GS")
    require(ctrl["rank_one_mu_zero"]["Householder"]["rel_residual"] == 0,"rank-one reflector")
    ElementTree.parse(out/"orthogonality.svg")
    print(f"{len(rows)} cells, {sum(map(len,cells.values()))} Gram values and coordinates, "
          "12 witness factorizations checked with exact fractions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("results"))
    try:
        main(parser.parse_args().directory)
    except ValueError as error:
        parser.exit(1, f"Audit failed: {error}\n")
