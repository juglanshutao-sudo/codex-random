"""Compare finite-horizon energy envelopes to direct propagation and a Gram matrix."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import json
from math import atan2, cos, hypot, log, sin, sqrt
from pathlib import Path

from gain import EnergyEnvelope
from timepath import cycle


def gram_endpoints(u, w, ns):
    # No determinant, eigenvalues of P, or Chebyshev identities enter this path.
    a, k, b, d = 1., 0., 0., 1.
    scale = 0.
    wanted = set(ns)
    for n in range(1, max(ns)+1):
        a, k = cycle(a, k, u, w)
        b, d = cycle(b, d, u, w)
        magnitude = max(abs(a), abs(k), abs(b), abs(d))
        if magnitude > 1e60:
            a, b, k, d = a/magnitude, b/magnitude, k/magnitude, d/magnitude
            scale += log(magnitude)
        if n in wanted:
            aa, bb, ab = a*a+k*k, b*b+d*d, a*b+k*d
            gap = hypot(aa-bb, 2*ab)
            lam = (aa+bb+gap)/2
            # For repeated singular values every direction is a maximizer.
            phi = atan2(2*ab, aa-bb)/2
            yield n, log(lam)+2*scale, phi


def scalar_from_angle(u, w, n, phi):
    x, p = cos(phi), sin(phi)
    initial_norm = hypot(x, p)
    scale = 0.
    for _ in range(n):
        x, p = cycle(x, p, u, w)
        norm = hypot(x, p)
        if norm > 1e60:
            x, p, scale = x/norm, p/norm, scale+log(norm)
    return 2*(scale+log(hypot(x, p))-log(initial_norm))


def compare(u, w, ns, angles=False):
    model = EnergyEnvelope.from_steps(u, w)
    for n, measured, phi in gram_endpoints(float(u), float(w), ns):
        predicted = model.log_gain(n)
        row = dict(u=str(u), w=str(w), n=n, log_gain_closed=predicted,
                   log_gain_gram=measured, abs_error=abs(measured-predicted), angle_rad=phi)
        if angles:
            row["log_gain_scalar"] = scalar_from_angle(float(u), float(w), n, phi)
            row["scalar_abs_error"] = abs(row["log_gain_scalar"]-predicted)
        yield row


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        output = csv.DictWriter(stream, fieldnames=list(rows[0]))
        output.writeheader()
        output.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--edge-data", type=Path,
                        default=Path(__file__).resolve().parent/"results/edge_windows.csv")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    grid = [row for i in range(1, 40) for j in range(1, 40) for row in
            compare(Q(i,20), Q(j,20), (1,8,32,128,512))]
    edges = [row for u in (Q(8,5), Q(37,20)) for delta in
             (Q(-1,100), Q(-1,10000), Q(-1,1000000), Q(0), Q(1,1000000), Q(1,10000), Q(1,100))
             for row in compare(u, 4/u-u+delta, [2**i for i in range(3,15)])]
    angles = [row for u,w in [(Q(4,5),Q(19,10)), (Q(27,20),Q(27,20)), (Q(8,5),Q(9,10)),
                              (Q(8,5),Q(899999,1000000))] for row in compare(u,w,(1,32,512), True)]
    write(args.out/"gain_grid.csv", grid)
    write(args.out/"gain_edges.csv", edges)
    write(args.out/"gain_angles.csv", angles)
    counts = {n: Counter() for n in (32,128,512)}
    with args.edge_data.open(newline="") as stream:
        for row in csv.DictReader(stream):
            n = int(row["n"])
            if n in counts:
                label = row["diagnosis"]
                counts[n]["unresolved" if label == "unresolved" else
                          "correct" if label == row["label"] else "wrong"] += 1
    summary = dict(grid_comparisons=len(grid), edge_comparisons=len(edges),
                   direction_comparisons=len(angles), edge_window_counts=counts,
                   max_grid_error=max(r["abs_error"] for r in grid),
                   max_edge_error=max(r["abs_error"] for r in edges),
                   max_direction_error=max(r["scalar_abs_error"] for r in angles),
                   sqrt2_abs_loggain=max(abs(g) for _,g,_ in
                                         gram_endpoints(sqrt(2),sqrt(2),(1,32,512))))
    summary["checks"] = dict(grid=summary["max_grid_error"] <= 2e-8,
                             edge=summary["max_edge_error"] <= 2e-6,
                             direction=summary["max_direction_error"] <= 2e-8,
                             identity=summary["sqrt2_abs_loggain"] <= 1e-10,
                             edge_samples=all(sum(c.values()) == 14 for c in counts.values()))
    payload = json.dumps(summary, indent=2, sort_keys=True)
    (args.out/"gain_summary.json").write_text(payload+"\n")
    print(payload)
    if not all(summary["checks"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
