"""Reproduce the deterministic study in docs/protocol.md with the standard library."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import json
from math import exp, sqrt
from pathlib import Path

from model import floquet
from timepath import cycle, finite_label, observe, trajectories


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sample(u, w):
    c, label, growth, rho = floquet(u, w)
    checkpoints = (8, 16, 32, 64, 128, 256, 512)
    s, t = float(u), float(w)
    records = observe(s, t, checkpoints)
    (a, k), (b, d) = (cycle(1., 0., s, t), cycle(0., 1., s, t))
    slope = (records[512][0]-records[256][0])/256
    far = abs(abs(c)-1) >= Q(1, 50)
    row = dict(omega=1, u=s, w=t, c_exact=str(c), label=label, rho=rho,
               g_cycle=growth, g_time=growth/(s+t), observed_c=(a+d)/2,
               c_error=abs(float(c)-(a+d)/2), det_error=abs(a*d-b*k-1),
               far=int(far), slope_256_512=slope, slope_error=abs(slope-growth))
    for n in checkpoints:
        row[f"log_norm_{n}"], row[f"log_peak_{n}"] = records[n]
    for n in (32, 128, 512):
        row[f"diagnosis_{n}"] = finite_label(records, n)
    return row


def edges():
    rows, first = [], []
    ns = [2**i for i in range(3, 15)]
    for u in (Q(8, 5), Q(37, 20)):
        for delta in (Q(-1, 100), Q(-1, 10000), Q(-1, 1000000), Q(0),
                      Q(1, 1000000), Q(1, 10000), Q(1, 100)):
            w = 4/u-u+delta
            c, label, growth, _ = floquet(u, w)
            records = observe(float(u), float(w), [2, 4]+ns)
            guesses = [finite_label(records, n) for n in ns]
            reliable = next((n for i, n in enumerate(ns[:-1]) if
                             all(guess == label for guess in guesses[i:])), None)
            descriptor = dict(u_exact=str(u), w_exact=str(w), delta_exact=str(delta),
                              c_exact=str(c), label=label, g_cycle=growth)
            for n, guess in zip(ns, guesses):
                rows.append(dict(**descriptor, n=n, log_norm=records[n][0],
                                 log_peak=records[n][1], diagnosis=guess))
            first.append(dict(**descriptor, first_reliable_n=reliable))
    return rows, first


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--out", type=Path, required=True)
    out = arg.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    grid = [sample(Q(i, 20), Q(j, 20)) for i in range(1, 40) for j in range(1, 40)]
    write_rows(out/"grid.csv", grid)
    off = [sample(Q(873, 1000), Q(1921, 1000)), sample(Q(873, 1000), Q(21, 20))]
    write_rows(out/"off_grid.csv", off)
    scans, first = edges()
    write_rows(out/"edge_windows.csv", scans)
    write_rows(out/"edge_first.csv", first)
    far = [r for r in grid if r["far"]]
    far_exp = [r for r in far if r["label"] == "exponential"]
    finite = {}
    for n in (32, 128, 512):
        counts = Counter()
        for row in grid:
            guess = row[f"diagnosis_{n}"]
            counts["unresolved" if guess == "unresolved" else
                   "correct" if guess == row["label"] else "wrong"] += 1
        finite[n] = {k: counts[k] for k in ("correct", "wrong", "unresolved")}
    diag = observe(sqrt(2), sqrt(2), [256, 512])
    linear = observe(1.6, .9, [256, 512])
    trajectories_rows = list(trajectories(1., .8, 1.9, 128))
    write_rows(out/"witness_trajectories.csv", trajectories_rows)
    special = []
    for name, u, w, label in [("strict_interior", .8, 1.9, "exponential"),
                              ("mean_step", 1.35, 1.35, "bounded"),
                              ("jordan_edge", 1.6, .9, "linear"),
                              ("sqrt2_identity", sqrt(2), sqrt(2), "bounded")]:
        rr = observe(u, w, [2**j for j in range(10)])
        for n, (value, peak) in rr.items():
            special.append(dict(name=name, label=label, u=u, w=w, n=n,
                                log_norm=value, log_peak=peak))
    write_rows(out/"witness_norms.csv", special)
    c, label, growth, _ = floquet(Q(4, 5), Q(19, 10))
    linear_ratio = exp(linear[512][0]-linear[256][0])
    far_misses = sum((r["slope_256_512"] > .05) != (r["label"] == "exponential") for r in far)
    max_c_error = max(r["c_error"] for r in grid+off)
    max_det_error = max(r["det_error"] for r in grid+off)
    max_growth_error = max(r["slope_error"] for r in far_exp)
    swap_misses = sum((r["c_exact"], r["g_cycle"]) !=
                      (grid[(i%39)*39+i//39]["c_exact"], grid[(i%39)*39+i//39]["g_cycle"])
                      for i, r in enumerate(grid))
    checks = dict(one_period=max_c_error <= 2e-12 and max_det_error <= 2e-12,
                  far_classification=far_misses == 0, far_growth=max_growth_error <= .01,
                  swapping=swap_misses == 0, linear=1.98 <= linear_ratio <= 2.02,
                  identity=abs(exp(diag[512][0])-sqrt(2)) <= 1e-10,
                  unstable=c == Q(-12599, 10000) and label == "exponential" and
                  abs(growth-.706205) < 1e-6,
                  mean=floquet(Q(27, 20), Q(27, 20))[1] == "bounded")
    summary = dict(labels=dict(Counter(r["label"] for r in grid)), grid_size=len(grid),
                   far_count=len(far), far_exponential=len(far_exp), far_misses=far_misses,
                   max_c_error=max_c_error, max_det_error=max_det_error,
                   max_far_exp_slope_error=max_growth_error, swap_misses=swap_misses,
                   linear_norm_ratio=linear_ratio, sqrt2_numeric_norm=exp(diag[512][0]),
                   finite_windows=finite, checks=checks)
    payload = json.dumps(summary, indent=2, sort_keys=True)
    (out/"summary.json").write_text(payload+"\n")
    print(payload)
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
