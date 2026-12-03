"""Run the registered 32-seed comparisons and export raw estimates, CSV, figure."""
import argparse
import csv
from pathlib import Path

import numpy as np

from flash import record
from inverse import FO_HALF, estimates

WIDTHS = (0, .05, .10, .125, .25, .5, 1, 2)
REGIMES = {
    "fine": (.05, .002, 0), "coarse": (.35, .01, 0),
    "early": (.10, .005, -.12), "late": (.10, .005, .12),
}
METHODS = ("onset", "centroid", "box_fit")


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    thickness, alpha = 1, 10
    ideal = FO_HALF*thickness**2/alpha
    with (out/"trials.csv").open("w", newline="") as raw:
        log = csv.writer(raw)
        log.writerow(["regime", "width_over_half", "sample_over_half", "offset_over_half", "noise_sd",
                      "seed", "method", "true_mm2_s", "estimated_mm2_s", "error_pct"])
        for regime, (sample, noise, shift) in REGIMES.items():
            for w in WIDTHS:
                t, clean, _ = record(thickness, alpha, w*ideal, sample*ideal, shift*ideal, 0, 0)
                errors = {name: [] for name in METHODS}
                for seed in range(32):
                    y = clean + np.random.default_rng(seed).normal(0, noise, len(t))
                    for name, val in estimates(t, y, thickness, w*ideal).items():
                        err = (val/alpha - 1)*100
                        log.writerow([regime, w, sample, shift, noise, seed, name, alpha, val, err])
                        errors[name].append(err)
                for name, values in errors.items():
                    finite = np.asarray(values)[np.isfinite(values)]
                    rows.append(dict(regime=regime, width_over_half=w, method=name,
                                     n_valid=len(finite), n_trials=len(values),
                                     mean_bias_pct=np.mean(finite), variance_pct2=np.var(finite, ddof=1),
                                     p95_abs_pct=np.percentile(np.abs(finite), 95),
                                     frac_abs_gt5=np.mean(np.abs(finite)>5)))
    with (out/"groups.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    figure(rows, out/"bias.png")
    return rows


def figure(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#484b53", "#9a5704", "#126776"]
    names = ["Parker onset", "Pulse centroid", "Square-pulse fit"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7.8), sharex=True, sharey=True)
    for ax, (regime, (dt, noise, shift)) in zip(axes.flat, REGIMES.items()):
        ax.axhspan(-5, 5, color="#dbefea", alpha=.8)
        ax.axhline(0, color="#566764", lw=.65)
        for key, label, color, marker in zip(METHODS, names, colors, ["o","s","^"]):
            group = [r for r in rows if r["regime"]==regime and r["method"]==key]
            ax.plot(range(len(group)), [r["mean_bias_pct"] for r in group], label=label,
                    c=color, marker=marker, ms=4, lw=1.6)
        ax.set_title(f"{regime.capitalize()}   ·   Δt/t* {dt:g}   ·   clock {shift:+g} t*", loc="left", fontsize=11)
        ax.set_xticks(range(len(WIDTHS)), [str(w).lstrip("0") if w else "0" for w in WIDTHS])
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    fig.suptitle("Finite flash duration and diffusivity bias", x=.07, y=.985,
                 ha="left", fontsize=19, weight="bold")
    fig.text(.07,.928,"Mean over 32 paired noise draws per width. Shading marks the ±5% band.", fontsize=11)
    fig.supxlabel("Pulse duration / ideal half-rise time  (tested settings)", y=.067)
    fig.supylabel("Mean signed diffusivity error  (%)", x=.018)
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.subplots_adjust(left=.095, right=.98, bottom=.15, top=.85, hspace=.3, wspace=.13)
    fig.savefig(path, dpi=140, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("study-output"))
    args = parser.parse_args()
    rows = run(args.out)
    print(f"{len(rows)} groups, {sum(r['n_valid'] for r in rows)} finite estimates")

