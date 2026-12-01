"""Reproduce the registered paired Monte Carlo study and its evidence files."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from circles import fit_circles
from sensitivity import extreme_cases, from_line, tail_resampling


SPANS = (10, 30, 60, 120, 300)
SIGMAS = (.001, .01, .04)
METHODS = ("kasa", "geometric")
REPLICATES = 96
TRANSLATIONS = {"origin": (0., 0.), "shifted": (1e7, -1e7)}


def sample(span, sigma_index, replicate, count=32):
    angles = np.linspace(-np.radians(span) / 2, np.radians(span) / 2, count)
    key = [20261201, span, sigma_index, replicate]
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(key)))
    return np.column_stack((np.cos(angles), np.sin(angles))) + rng.normal(
        0., SIGMAS[sigma_index], size=(count, 2))


def collect():
    rows = []
    translations = []
    for span in SPANS:
        for si, sigma in enumerate(SIGMAS):
            for rep in range(REPLICATES):
                cloud = sample(span, si, rep)
                matched = {}
                for frame, center in TRANSLATIONS.items():
                    for fit in fit_circles(cloud + center):
                        err = fit.radius - 1. if fit.status == "ok" else None
                        row = dict(span=span, sigma=sigma, rep=rep, frame=frame,
                                   method=fit.method, status=fit.status, x=fit.x, y=fit.y,
                                   radius=fit.radius, signed_error=err, center_error=None,
                                   radial_rms=fit.rms, jac_condition=fit.jac_condition, nfev=fit.nfev,
                                   line_rms=fit.line_rms, diagnostics="|".join(fit.diagnostics))
                        if err is not None:
                            row["center_error"] = math.hypot(fit.x-center[0], fit.y-center[1])
                        rows.append(row)
                        if frame == "origin":
                            matched[fit.method] = row
                        else:
                            first = matched[fit.method]
                            diff = None if first["radius"] is None or fit.radius is None else abs(first["radius"] - fit.radius)
                            translations.append(dict(span=span, sigma=sigma, rep=rep, method=fit.method,
                                                     mismatch=first["status"] != fit.status, radius_difference=diff))
    return rows, translations


def nearest(values, quantile):
    return sorted(values)[math.ceil(quantile * len(values)) - 1]


def summarize(rows):
    summaries = []
    for span in SPANS:
        for sigma in SIGMAS:
            for frame in TRANSLATIONS:
                for method in METHODS:
                    group = [r for r in rows if (r["span"], r["sigma"], r["frame"], r["method"])
                             == (span, sigma, frame, method)]
                    finite = [r for r in group if r["status"] == "ok"]
                    ae = [abs(r["signed_error"]) if r["status"] == "ok" else math.inf for r in group]
                    summaries.append(dict(
                        span=span, sigma=sigma, frame=frame, method=method, total=len(group),
                        failed=len(group)-len(finite),
                        median_signed=float(np.median([r["signed_error"] for r in finite])) if finite else None,
                        median_abs=nearest(ae, .50), p95_abs=nearest(ae, .95),
                        median_condition=nearest([r["jac_condition"] or math.inf for r in finite], .5) if finite else None,
                    ))
    return summaries


def decisions(groups):
    mid = {(g["span"], g["method"]): g for g in groups if g["sigma"] == .01 and g["frame"] == "origin"}
    values = [
        ("H1", "30° Kåsa median signed error < −0.20", mid[30, "kasa"]["median_signed"], -.2, "<"),
        ("H2", "60° geometric median absolute error < Kåsa", mid[60, "geometric"]["median_abs"],
         mid[60, "kasa"]["median_abs"], "<"),
        ("H3", "10° geometric q95 absolute error > Kåsa", mid[10, "geometric"]["p95_abs"],
         mid[10, "kasa"]["p95_abs"], ">"),
    ]
    return [dict(hypothesis=name, decision=statement, left=a, right=b, measured_difference=a-b,
                 supported=(a < b if sign == "<" else a > b)) for name, statement, a, b, sign in values]


def write_csv(destination, rows, compress=False):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    raw = stream.getvalue().encode("utf-8")
    destination.write_bytes(gzip.compress(raw, mtime=0) if compress else raw)


def plot(groups, dest):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
    for ax, metric, title in zip(axes, ("median_abs", "p95_abs"), ("Median absolute error", "95th-percentile absolute error")):
        for method, color, marker in zip(METHODS, ("#225d77", "#bb4b26"), ("o", "s")):
            series = [g for g in groups if g["sigma"] == .01 and g["frame"] == "origin" and g["method"] == method]
            ax.plot(SPANS, [g[metric] for g in series], color=color, marker=marker, label={'kasa': 'Kåsa', 'geometric': 'Geometric'}[method])
        ax.set(xscale="log", yscale="log", xlabel="Measured arc (degrees)", ylabel="Absolute radius error / true radius",
               title=title, xticks=SPANS, xticklabels=SPANS)
        ax.grid(which="major", alpha=.2)
        ax.legend(frameon=False)
    fig.suptitle("Radius recovery from 32 points  ·  1% coordinate noise", fontsize=14)
    fig.savefig(dest, dpi=150)
    plt.close(fig)


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    rows, translations = collect()
    groups = summarize(rows)
    write_csv(out / "fits.csv.gz", rows, True)
    write_csv(out / "translations.csv.gz", translations, True)
    write_csv(out / "summary.csv", groups)
    tails = sorted((r for r in rows if r["frame"] == "origin" and r["method"] == "geometric" and r["status"] == "ok"),
                   key=lambda r: abs(r["signed_error"]), reverse=True)[:5]
    write_csv(out / "tail_cases.csv", tails)
    first = tails[0]
    points = sample(first["span"], SIGMAS.index(first["sigma"]), first["rep"])
    np.savetxt(out / "worst_finite_points.csv", points, delimiter=",", header="x,y", comments="")
    stats = {}
    for method in METHODS:
        pairs = [r for r in translations if r["method"] == method]
        deltas = [r["radius_difference"] for r in pairs if r["radius_difference"] is not None]
        stats[method] = dict(pairs=len(pairs), finite_pairs=len(deltas), status_mismatches=sum(r["mismatch"] for r in pairs),
                             p95_radius_difference=nearest(deltas, .95), max_radius_difference=max(deltas))
    report = dict(rows=len(rows), independent_clouds=len(rows)//4, decisions=decisions(groups),
                  failures=sum(r["status"] != "ok" for r in rows), translation=stats)
    (out / "decisions.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    sensitivity = tail_resampling(rows)
    # Probe whether H3 survives a different local parameterization on the same data.
    alternatives = []
    for rep in range(REPLICATES):
        alternate = from_line(sample(10, SIGMAS.index(.01), rep))
        primary = next(r for r in rows if r["span"] == 10 and r["sigma"] == .01 and
                       r["frame"] == "origin" and r["rep"] == rep and r["method"] == "geometric")
        alternatives.append(dict(rep=rep, primary_radius=primary["radius"], primary_rms=primary["radial_rms"],
                                 **alternate))
    alternative_errors = [abs(r["curvature_fit_radius"] - 1) if r["curvature_fit_radius"] is not None
                          else math.inf for r in alternatives]
    sensitivity["alternate_geometric_q95_abs"] = nearest(alternative_errors, .95)
    sensitivity["alternate_geometric_failures"] = sum(not math.isfinite(v) for v in alternative_errors)
    write_csv(out / "h3_curvature_fits.csv", alternatives)
    (out / "tail_resampling.json").write_text(json.dumps(sensitivity, indent=2, allow_nan=False) + "\n")
    write_csv(out / "line_comparisons.csv", extreme_cases(rows, translations, sample, SIGMAS, TRANSLATIONS))
    plot(groups, out / "radius-errors.png")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    run(parser.parse_args().out)
