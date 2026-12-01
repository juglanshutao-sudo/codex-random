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
