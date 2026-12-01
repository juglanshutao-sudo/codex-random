#!/usr/bin/env python3
"""Export a one-phase melting experiment or replay the registered sweep."""
import argparse
import csv
import json
import math
from pathlib import Path

from model import Similarity, simulate

GRIDS = (32, 64, 128)
STEFAN = (.2, 1., 3.)
WIDTHS = (0., .0125, .025, .05, .1, .2)
TIMES = (.01, .025, .05)
TOL = 1e-10


def csv_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_case(args):
    samples = simulate(args.ste, args.width, args.cells, args.length, args.fourier, args.times)
    regular = Similarity.solve(args.ste, args.width)
    sharp = Similarity.solve(args.ste, 0)
    profiles = []
    for row, temperatures, fractions, energies in samples:
        for i, (temp, fraction, enthalpy) in enumerate(zip(temperatures, fractions, energies)):
            x = (i+.5)*row["dx"]
            t = row["time"]
            ref_temp, ref_fraction = regular.state(x, t)
            profiles.append(dict(time=t, cell=i, x=x, T=temp, f=fraction, H=enthalpy,
                                 regular_T=ref_temp, regular_f=ref_fraction,
                                 sharp_T=sharp.state(x, t)[0]))
    args.out.mkdir(parents=True, exist_ok=True)
    csv_rows(args.out/"trajectory.csv", [snap[0] for snap in samples])
    csv_rows(args.out/"profiles.csv", profiles)
    print(f"{len(samples)} samples, {len(profiles)} cell profiles in {args.out}")


def halving_rows(by_width):
    comparisons = []
    for small, big in zip(WIDTHS[1:-1], WIDTHS[2:]):
        finer = by_width[small]
        wider = by_width[big]
        for lo, hi in zip(finer, wider):
            for estimator in ("half", "volume"):
                narrow_error = abs(lo[estimator+"_total_error"])
                wide_error = abs(hi[estimator+"_total_error"])
                delta = narrow_error-wide_error
                verdict = "worse" if delta > TOL else "better" if delta < -TOL else "tie"
                comparisons.append(dict(ste=lo["ste"], cells=lo["cells"], time=lo["time"],
                                        estimator=estimator, wide=big, narrow=small,
                                        wide_abs_error=wide_error, narrow_abs_error=narrow_error,
                                        narrow_minus_wide=delta, verdict=verdict))
    return comparisons


def sensitivity(witness):
    out = []
    ste, n = witness["ste"], witness["cells"]
    # Preserve the complete prior sample schedule so each comparison isolates one factor.
    times = [t for t in TIMES if t <= witness["time"]]
    for control, cells, length, fo in (("default", n, 1., .25), ("half_dt", n, 1., .125),
                                        ("double_domain_fixed_dx", 2*n, 2., .25)):
        for width in (witness["wide"], witness["narrow"]):
            row = simulate(ste, width, cells, length, fo, times)[-1][0]
            out.append(dict(control=control, **row))
    return out


def summarize(rows, pairs):
    first = [r for r in pairs if r["estimator"] == "half"]
    witness = max(first, key=lambda r: r["narrow_minus_wide"])
    counts = {metric: {verdict: sum(r["estimator"] == metric and r["verdict"] == verdict
                                    for r in pairs) for verdict in ("better", "worse", "tie")}
              for metric in ("half", "volume")}
    rms = []
    for n in GRIDS:
        for method in ("sharp", "regular"):
            select = [r for r in rows if r["cells"] == n and (r["width"] == 0) == (method == "sharp")]
            rms.append(dict(cells=n, method=method, samples=len(select), **{
                col: math.sqrt(math.fsum(r[col]**2 for r in select)/len(select))
                for col in ("half_grid_error", "volume_grid_error", "half_total_error",
                            "volume_total_error")}))
    result = dict(hypothesis="Halving a positive melt interval never increases absolute half-front error.",
                  verdict="refuted_on_declared_grid" if counts["half"]["worse"] else "no_witness_on_declared_grid",
                  comparisons=counts, sharp_front_time_samples=len(rows), tie_tolerance=TOL,
                  max_abs_conservation_residual=max(abs(r["balance_residual"]) for r in rows),
                  max_far_reference_temperature=max(r["far_reference_T"] for r in rows),
                  largest_half_front_worsening=witness)
    return result, rms


def run_study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, pairs = [], []
    for ste in STEFAN:
        for n in GRIDS:
            by_width = {}
            for width in WIDTHS:
                by_width[width] = [state[0] for state in simulate(ste, width, n, 1., .25, TIMES)]
                rows.extend(by_width[width])
            pairs.extend(halving_rows(by_width))
    result, rms = summarize(rows, pairs)
    csv_rows(out/"sweep.csv", rows)
    csv_rows(out/"halvings.csv", pairs)
    csv_rows(out/"convergence.csv", rms)
    controls = [dict(scenario="largest_worsening", **r)
                for r in sensitivity(result["largest_half_front_worsening"])]
    # Stress tail reflection at the largest diffusivity/longest time, with sharp control.
    for control, n, length, fo in (("default", 64, 1., .25), ("half_dt", 64, 1., .125),
                                   ("double_domain_fixed_dx", 128, 2., .25)):
        for width in (0., .2):
            r = simulate(3., width, n, length, fo, TIMES)[-1][0]
            controls.append(dict(scenario="broad_tail", control=control, **r))
    csv_rows(out/"sensitivity.csv", controls)
    (out/"summary.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    case = sub.add_parser("case", help="export single-run trajectories and cell profiles")
    case.add_argument("--ste", type=float, default=1.)
    case.add_argument("--width", type=float, default=.05)
    case.add_argument("--cells", type=int, default=64)
    case.add_argument("--length", type=float, default=1.)
    case.add_argument("--fourier", type=float, default=.25)
    case.add_argument("--times", type=float, nargs="+", default=list(TIMES))
    case.add_argument("--out", type=Path, required=True)
    study = sub.add_parser("study", help="repeat the complete preregistered sweep")
    study.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        if args.action == "case":
            run_case(args)
        else:
            run_study(args.out)
    except (ValueError, OSError) as err:
        p.exit(2, f"error: {err}\n")


if __name__ == "__main__":
    main()
