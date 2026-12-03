"""Compare exact-spectrum-equivalent coordinate systems after input rounding."""
import argparse
import csv
import math
from fractions import Fraction
from pathlib import Path
import struct

from experiment import run_cell, write_csv, write_json
from qr_lab import METHODS, lauchli

N = 15
PRECISIONS = ("binary32","binary64")
LAYOUTS = ("sparse","mixed")
INPUT_FIELDS = ("precision","k","layout","n","mu_exact","z_plus_hex","z_minus_hex",
                "alpha_exact","beta_exact","stored_rank","kappa_intended","kappa_stored")
DATA_FIELDS = ("precision","k","layout","method","status","projections","orth_fro",
               "orth_max","rel_residual","worst_i","worst_j","worst_dot")


def round_input(value, precision):
    """Nearest even IEEE value to a nonnegative Fraction, including exact midpoints."""
    float_code, int_code = ("!f","!I") if precision == "binary32" else ("!d","!Q")
    bits, = struct.unpack(int_code,struct.pack(float_code,float(value)))
    def unpack(i):
        return struct.unpack(float_code,struct.pack(int_code,i))[0]
    candidates = range(max(0,bits-1),bits+2)
    best = min(candidates,key=lambda i:(abs(Fraction(unpack(i))-value),i%2))
    return unpack(best)


def walsh_columns(n, high, low):
    return [[low if bin(i & j).count("1") % 2 else high for i in range(16)]
            for j in range(1,n+1)]


def stored_input(n, mu, precision, layout):
    if layout == "sparse":
        low = high = None
        mu_stored = round_input(mu,precision)
        alpha, beta = Fraction(1), Fraction(mu_stored)
        cols = lauchli(n,mu_stored)
    else:
        high, low = (round_input((1+sign*mu)/4,precision) for sign in (1,-1))
        alpha = 2*(Fraction(high)+Fraction(low))
        beta = 2*(Fraction(high)-Fraction(low))
        cols = walsh_columns(n,high,low)
    rank = n if beta else 1
    cond = math.hypot(math.sqrt(n)*float(alpha),float(beta))/float(beta) if beta else 'inf'
    return cols, dict(n=n,mu_exact=str(mu),z_plus_hex=high.hex() if high is not None else "",
                      z_minus_hex=low.hex() if low is not None else "",alpha_exact=str(alpha),
                      beta_exact=str(beta),stored_rank=rank,kappa_intended=math.hypot(math.sqrt(n),float(mu))/float(mu),
                      kappa_stored=cond)


def external_controls():
    mu = Fraction(1,2**25)
    sparse = [c+[0.0]*7 for c in lauchli(8,float(mu))]
    dense, _ = stored_input(8,mu,"binary64","mixed")
    diagonal = [[(2.**-40 if i == 7 else 1.) if i == j else 0. for i in range(8)] for j in range(8)]
    return {name:{m:run_cell(a,m,"binary64")[0] for m in METHODS}
            for name,a in (("literature_8x16_sparse",sparse),("literature_8x16_mixed",dense),
                           ("reproduction_diagonal",diagonal))}


def make_figure(data, inputs, path):
    # Only the full-rank part has a unique n-dimensional input column space.
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 770" role="img" aria-labelledby="t d">',
           '<title id="t">How rotating a Läuchli matrix changes the effect of rounding</title>',
           '<desc id="d">Maximum Gram error in sparse and mixed coordinates, grouped by arithmetic precision and projection count. A shaded band marks loss of stored rank in mixed coordinates.</desc>',
           '<rect width="1010" height="770" fill="#faf9f5"/><g fill="#152d36" font-family="DejaVu Sans,Arial,sans-serif">',
           '<text x="34" y="45" font-size="28" font-weight="bold">Same exact spectrum, different stored columns</text>',
           '<text x="35" y="75" font-size="15">15 columns · one or two classical projection passes · maximum entry of |QᵀQ − I|</text>',
           '<path d="M38,104h35" stroke="#a53529" stroke-width="3"/><text x="80" y="110" font-size="14">Sparse</text>',
           '<path d="M178,104h35" stroke="#146a87" stroke-width="3" stroke-dasharray="7 3"/><text x="220" y="110" font-size="14">Hadamard mixed</text>',
           '<rect x="397" y="96" width="33" height="12" fill="#dce4e2"/><text x="439" y="110" font-size="14">Mixed input stored at rank 1</text>']
    for p, left, method, offset in (("binary32",78,"CGS",0),("binary64",563,"CGS",0),
                                   ("binary32",78,"CGS2",295),("binary64",563,"CGS2",295)):
        width, top, bottom = 390,164+offset,369+offset
        def x(k):
            return left + k*width/18
        def y(error):
            return bottom-(max(-18, math.log10(error)) + 18)*(bottom-top)/18 if error>0 else bottom
        cutoff = min(r['k'] for r in inputs if r['precision']==p and r['stored_rank']==1)
        svg.append(f'<text x="{left}" y="{147+offset}" font-size="18" font-weight="bold">{p} · {method}</text>')
        svg.append(f'<rect x="{x(cutoff):.2f}" y="{top}" width="{x(18)-x(cutoff):.2f}" height="{bottom-top}" fill="#dce4e2"/>')
        for exponent in (-18,-15,-12,-9,-6,-3,0):
            yy=y(10.**exponent)
            svg.append(f'<path d="M{left},{yy:.2f}h{width}" stroke="#c6ceca"/><text x="{left-7}" y="{yy+4:.2f}" text-anchor="end" font-size="12">10^{exponent}</text>')
        for k in range(0,19,3):
            svg.append(f'<text x="{x(k):.2f}" y="{391+offset}" text-anchor="middle" font-size="12">{k}</text>')
        for layout,color,dash in (("sparse","#a53529",""),("mixed","#146a87","7 3")):
            coords = []
            for r in data:
                if (r['precision'],r['layout'],r['method']) != (p,layout,method):
                    continue
                if r['status']=="ok" and (layout=="sparse" or r['k']<cutoff):
                    coords.append(f'{x(r["k"]):.2f},{y(r["orth_max"]):.2f}')
            svg.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" stroke-dasharray="{dash}" points="{" ".join(coords)}"/>')
        svg.append(f'<text x="{left+width/2}" y="{419+offset}" font-size="13" text-anchor="middle">k,  μ = 10⁻ᵏ</text>')
    svg.append('<text x="35" y="748" font-size="13">The mixed curve stops at its last full-rank input. All attempts, including reported breakdowns, remain in the CSV.</text></g></svg>')
    path.write_text("\n".join(svg)+"\n")


def redraw(out, plot):
    with (out/"stored-inputs.csv").open(newline="") as f:
        inputs = [r | {"k":int(r["k"]),"stored_rank":int(r["stored_rank"])} for r in csv.DictReader(f)]
    with (out/"solver-results.csv").open(newline="") as f:
        data = [r | {"k":int(r["k"]),"orth_max":float(r["orth_max"]) if r["orth_max"] else None}
                for r in csv.DictReader(f)]
    make_figure(data,inputs,plot)


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    inputs, data = [], []
    for p in PRECISIONS:
        for k in range(19):
            for layout in LAYOUTS:
                ident = dict(precision=p,k=k,layout=layout)
                cols, metadata = stored_input(N,Fraction(1,10**k),p,layout)
                inputs.append(ident | metadata)
                for method in METHODS:
                    metrics,_ = run_cell(cols,method,p)
                    data.append(ident | {"method":method} | metrics)
    write_csv(out/"stored-inputs.csv",inputs,INPUT_FIELDS)
    write_csv(out/"solver-results.csv",data,DATA_FIELDS)
    write_json(out/"external-controls.json",external_controls())
    make_figure(data,inputs,out/"coordinates.svg")
    for p in PRECISIONS:
        cutoff = min(r['k'] for r in inputs if r['precision']==p and r['stored_rank']==1)
        failures = sum(r['precision']==p and r['status']!='ok' for r in data)
        print(f"{p}: mixed rank loss first k={cutoff}, solver breakdowns={failures}")
    print(f"{len(inputs)} inputs, {len(data)} solver attempts")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("coordinates"))
    parser.add_argument("--redraw",type=Path,metavar="SVG",help="redraw the stored CSV files to this SVG")
    args=parser.parse_args()
    if args.redraw:
        redraw(args.out,args.redraw)
    else:
        run(args.out)
