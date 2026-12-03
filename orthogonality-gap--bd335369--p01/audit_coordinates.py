"""Check the extension with actual stored columns and an independent rational Gram."""
import argparse
import csv
import json
import math
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from audit import require, check_number
from coordinates import redraw, stored_input
from qr_lab import Breakdown, METHODS, factor


def load(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main(out):
    inputs = load(out/"stored-inputs.csv")
    attempts = load(out/"solver-results.csv")
    cases = {(p,k,layout) for p in ("binary32","binary64") for k in range(19) for layout in ("mixed","sparse")}
    def key(r):
        return r["precision"],int(r["k"]),r["layout"]
    require(len(inputs)==len(cases) and {key(r) for r in inputs}==cases,"input coverage")
    rows = {(*key(r),r["method"]):r for r in attempts}
    require(len(attempts)==len(rows) and rows.keys()=={(*c,m) for c in cases for m in METHODS},"attempt coverage")
    completed, failed = 0,0
    for record in inputs:
        p,k,layout = ident = key(record)
        n = int(record["n"])
        mu = Fraction(1,10**k)
        a,_ = stored_input(n,mu,p,layout)
        exact = [[Fraction(x) for x in c] for c in a]
        require(n==15 and Fraction(record["mu_exact"])==mu,f"{ident}: parameters")
        alpha, beta = Fraction(record["alpha_exact"]),Fraction(record["beta_exact"])
        if layout == "mixed":
            high, low = (float.fromhex(record[t]) for t in ("z_plus_hex","z_minus_hex"))
            require(set(x for c in a for x in c)=={high,low},f"{ident}: stored levels")
            require(Fraction(high)+Fraction(low)==alpha/2 and
                    Fraction(high)-Fraction(low)==beta/2,f"{ident}: recovered coefficients")
        else:
            require(alpha==1 and exact[0][1]==beta,f"{ident}: sparse coefficients")
        # Derive Gram entries directly from stored floats and only then compare with analytic form.
        for j,c in enumerate(exact):
            for i,b in enumerate(exact[:j+1]):
                require(sum(x*y for x,y in zip(b,c))==alpha**2+(i==j)*beta**2,
                        f"{ident}: stored Gram ({i},{j})")
        rank = n if beta else 1
        require(int(record["stored_rank"])==rank,f"{ident}: stored rank")
        cond = math.sqrt(float(n*alpha**2+beta**2))/abs(float(beta)) if beta else math.inf
        check_number(record["kappa_stored"],cond,(ident,"stored condition"))
        check_number(record["kappa_intended"], math.sqrt(float(n+mu**2))/float(mu),(ident,"intended condition"))
        for m in METHODS:
            row = rows[ident+(m,)]
            try:
                q,r,count = factor(a,m,p)
            except Breakdown as error:
                require(row["status"]==str(error) and int(row["projections"])==error.projections,
                        f"{ident}/{m}: breakdown")
                require(all(row[s]=="" for s in ("orth_max","orth_fro","worst_dot","rel_residual")),
                        f"{ident}/{m}: failed metrics")
                failed += 1
                continue
            require(row["status"]=="ok" and row["projections"]==("" if count is None else str(count)),
                    f"{ident}/{m}: result status or count")
            with localcontext() as ctx:
                ctx.prec = 95
                aa,qq,rr = ([[Decimal.from_float(x) for x in col] for col in mat] for mat in (a,q,r))
                gram = [(i,j,sum(x*y for x,y in zip(qi,qj))-int(i==j))
                        for j,qj in enumerate(qq) for i,qi in enumerate(qq[:j+1])]
                norm = sum(e*e*(1 if i==j else 2) for i,j,e in gram).sqrt()
                check_number(row["orth_fro"],norm,(ident,m,"orth_fro"))
                check_number(row["orth_max"],max(abs(e) for _,_,e in gram),(ident,m,"orth_max"))
                i,j,worst = max((t for t in gram if t[0]!=t[1]),key=lambda t:abs(t[2]))
                # Higher-precision sums can move a tie in the last digits. Verify the exported
                # pair attains the maximum and its dot product has the exported sign.
                pair=(int(row["worst_i"])-1,int(row["worst_j"])-1)
                value = next(e for i,j,e in gram if (i,j)==pair and i<j)
                check_number(abs(value),abs(worst),(ident,m,"worst pair"))
                check_number(row["worst_dot"],value,(ident,m,"worst dot"))
                qrows = list(zip(*qq))
                residual = sum((sum(v*w for v,w in zip(b,rr[j]))-x)**2
                               for j,c in enumerate(aa) for x,b in zip(c,qrows))
                check_number(row["rel_residual"],(residual/sum(x*x for c in aa for x in c)).sqrt(),
                             (ident,m,"residual"))
            completed += 1
    external = json.loads((out/"external-controls.json").read_text())
    for name, observed in (("literature_8x16_sparse",0.06961947755725502),
                           ("literature_8x16_mixed",0.14285714285714307)):
        check_number(external[name]["CGS"]["orth_max"], observed, (name,"external witness"))
    for m, r in external["reproduction_diagonal"].items():
        require(r["orth_max"]==0 and r["rel_residual"]==0,f"diagonal control {m}")
    ElementTree.parse(out/"coordinates.svg")
    with TemporaryDirectory() as tmp:
        image=Path(tmp)/"redrawn.svg"
        redraw(out,image)
        require(image.read_bytes()==(out/"coordinates.svg").read_bytes(),"SVG differs from stored data")
    print(f"{len(inputs)} exact stored Gram matrices, {completed} factor diagnostics at 95 digits, "
          f"{failed} recorded breakdowns, SVG redrawn from CSV")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",nargs="?",type=Path,default=Path("coordinates"))
    main(parser.parse_args().directory)
