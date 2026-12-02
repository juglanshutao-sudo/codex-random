"""Reproduce Radiant Rest's predefined grid and dimensional cooling curves."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from radiant import Body, dimensionless, errors

COLORS = {"nonlinear": "#142e43", "ambient": "#ac5428", "initial": "#008574"}


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def generate(directory):
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    start_ratios = np.geomspace(0.001, 3, 65)
    residuals = np.geomspace(0.001, 0.99, 49)
    grid = []
    for residual in residuals:
        for excess in start_ratios:
            times = dimensionless(excess, -np.log(residual))
            grid.append({"initial_excess_over_ambient": excess, "remaining_fraction": residual,
                         **{f"tau_{k}": v for k, v in times.items()},
                         **{f"error_pct_{k}": v for k, v in errors(times).items()}})
    save_csv(out / "errors.csv", grid)

    curve = []
    for residual in np.geomspace(1, 0.01, 101):
        target = 300 + 300 * residual
        if residual == 1:
            times = {k: 0 for k in COLORS}
        else:
            times = Body(300, 600, target, 900, 0.12, 0.8).solve()["time_s"]
        curve.append({"target_K": target, **{k + "_s": v for k, v in times.items()}})
    save_csv(out / "curve.csv", curve)
    draw(out / "cooling.png", grid, curve, start_ratios, residuals)
    result = {"cases": len(grid), "curve_points": len(curve), "error_unit": "percent of nonlinear time",
              "within_5pct": {m: sum(abs(float(row["error_pct_" + m])) <= 5 for row in grid)
                              for m in ("ambient", "initial")}}
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    compare_midpoint(out, grid, start_ratios, residuals)
    print(json.dumps(result))


def draw(path, grid, curve, start_ratios, residuals):
    figure, axes = plt.subplots(1, 3, figsize=(13, 4.2), layout="constrained")
    ax = axes[0]
    for method, color in COLORS.items():
        ax.plot([r[method+"_s"]/60 for r in curve], [r["target_K"] for r in curve],
                label=method, color=color, linewidth=2.2)
    ax.set(title="Cooling from 600 K", xlabel="Elapsed time (min)", ylabel="Body temperature (K)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.22)
    for ax, method in zip(axes[1:], ("ambient", "initial")):
        error = np.array([r["error_pct_"+method] for r in grid]).reshape(len(residuals), -1)
        norm = matplotlib.colors.LogNorm(vmin=0.001, vmax=1000)
        image = ax.pcolormesh(start_ratios, residuals, abs(error), norm=norm, cmap="cividis", shading="nearest")
        contour = ax.contour(start_ratios, residuals, abs(error), levels=[5], colors=["#fff"], linewidths=2)
        ax.clabel(contour, fmt="5%%", colors="white")
        ax.set(xscale="log", yscale="log", xlabel="Initial excess / enclosure temperature",
               title={"ambient":"Ambient tangent · late", "initial":"Initial secant · early"}[method])
    axes[1].set_ylabel("Fraction of initial excess remaining")
    figure.colorbar(image, ax=axes[1:], label="Absolute time error (%)", shrink=0.84, extend="both")
    figure.savefig(path, dpi=150)
    plt.close(figure)


def compare_midpoint(out, grid, start_ratios, residuals):
    """Post-registration comparison. The two original tables keep their schemas."""
    import math
    from scipy.optimize import brentq
    from radiant import conductance, midpoint_time
    from verify_grid import closed_time

    rows = []
    for row in grid:
        d, f = row["initial_excess_over_ambient"], row["remaining_fraction"]
        mid = midpoint_time(d, -math.log(f))
        rows.append({"initial_excess_over_ambient": d, "remaining_fraction": f,
                     "tau_log_midpoint": mid, "error_pct_log_midpoint": 100*(mid/row["tau_nonlinear"]-1)})
    save_csv(out / "midpoint.csv", rows)

    crossovers = []
    # Average inverse conductance increases strictly with the log drop.
    # At the equal-error point it equals the mean of the endpoint estimates.
    for d in start_ratios:
        midpoint_of_bounds = (0.25 + 1/conductance(d))/2
        def difference(L):
            return closed_time(d, math.exp(-L))/L - midpoint_of_bounds
        root = brentq(difference, 1e-4, 100)
        f = math.exp(-root)
        crossovers.append({"initial_excess_over_ambient": d, "remaining_fraction": f,
                           "both_abs_error_pct": 100*(0.25/midpoint_of_bounds-1)})
    save_csv(out / "crossovers.csv", crossovers)
    vals = np.array([r["error_pct_log_midpoint"] for r in rows])
    passing = int(np.sum(np.abs(vals) <= 5))
    report = {"cases": len(rows), "within_5pct": passing, "outside_5pct": len(rows)-passing,
              "most_negative": rows[int(vals.argmin())], "most_positive": rows[int(vals.argmax())]}
    (out/"midpoint-summary.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")

    fig, (ax, line) = plt.subplots(1, 2, figsize=(10.8, 4.25), layout="constrained")
    z = vals.reshape(len(residuals), len(start_ratios))
    im = ax.pcolormesh(start_ratios, residuals, z, cmap="RdBu_r", vmin=-25, vmax=25, shading="nearest")
    cs = ax.contour(start_ratios, residuals, z, levels=[-5,5], colors="#1d2834", linewidths=1.1)
    ax.clabel(cs, fmt="%+.0f%%", inline=False, fontsize=9)
    ax.set(xscale="log", yscale="log", title="One coefficient per target",
           xlabel="Initial excess / enclosure temperature", ylabel="Fraction of excess remaining")
    fig.colorbar(im, ax=ax, label="Midpoint time error (%)", shrink=0.85)
    for name, color in (("ambient", COLORS["ambient"]), ("initial", COLORS["initial"]), ("log_midpoint","#2a4972")):
        signed = []
        for f in residuals:
            L = -math.log(f)
            model = {"ambient": L/4, "initial": L/15, "log_midpoint": midpoint_time(1., L)}
            signed.append(100*(model[name]/closed_time(1., f)-1))
        line.plot(residuals, signed, label=name.replace("_"," "), color=color, linewidth=2)
    line.axhspan(-5, 5, alpha=.11, color="black")
    # d=1 slice: 323.37 K for 300 K enclosure and 600 K initial body.
    Lcross = brentq(lambda L: closed_time(1., math.exp(-L))/L-(1/4+1/15)/2, .1, 10)
    line.axvline(math.exp(-Lcross), color="#666", ls=":", lw=1.5, label="equal endpoint error magnitude")
    line.set(xscale="log", xlabel="Fraction of excess remaining", ylabel="Signed time error (%)",
             title="600 K body in a 300 K enclosure")
    line.legend(loc="upper left", frameon=False, fontsize=8)
    line.grid(alpha=.16)
    fig.savefig(out/"midpoint.png", dpi=150)
    plt.close(fig)
