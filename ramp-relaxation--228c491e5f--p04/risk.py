"""Post-hoc exact expected arm recovery error for the registered Maxwell design."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from relax import attenuation, design
from study import CELLS, STRAIN, TAUS, TRUTH


def risk_terms(first, actual, reported):
    """Return (mean squared relative bias, variance per unit Pa²) for both fits."""
    time = np.geomspace(first, 12., 32)
    step_design = design(time, 0, TAUS)
    # With a free intercept, each row of A⁺ mixes all time samples into a coefficient.
    # Noise is independent across samples. Sum squared weights to obtain its variance.
    weights = np.linalg.pinv(step_design)[1:]
    relative_variances = (weights**2).sum(axis=1) / (TRUTH[1:] * STRAIN * 1e6)**2
    true_factor = attenuation(actual, TAUS)
    terms = []
    for divisor in (np.ones(2), attenuation(reported, TAUS)):
        bias2 = np.mean((true_factor / divisor - 1)**2)
        variance_factor = np.mean(relative_variances / divisor**2)
        terms.append((bias2, variance_factor))
    return terms


def rmse(terms, noise_pa):
    return [math.sqrt(bias2 + noise_pa**2 * var) for bias2, var in terms]


def ratio(terms, noise_pa):
    step, ramp = rmse(terms, noise_pa)
    return ramp / step


def threshold_noise(terms, target):
    (bs, vs), (br, vr) = terms
    # Solve br + vr*s² = target² * (bs + vs*s²).
    return math.sqrt((target**2 * bs - br) / (vr - target**2 * vs))


def threshold_delay(actual, reported, target):
    # The four registered cells each bracket one ascending crossing on this interval.
    lo, hi = .25, 1.5
    if not ratio(risk_terms(lo, actual, reported), 300) < target < ratio(risk_terms(hi, actual, reported), 300):
        raise ValueError("crossing falls outside the analysed delay window")
    for _ in range(48):
        mid = (hi + lo) / 2
        if ratio(risk_terms(mid, actual, reported), 300) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def save_csv(path, header, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def render(path, curves):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(9, 4.4), layout="constrained")
    colors = ["#225baa", "#ba4526"]
    for i, (duration, scale) in enumerate(CELLS):
        noise, delays = curves[i]
        for axis, pairs in zip(axes, (noise, delays)):
            x, y = zip(*pairs)
            axis.plot(x, y, color=colors[i // 2], linestyle=["-", "--"][i % 2],
                      label=f"{duration:g} s, {scale-1:+.0%}", linewidth=2)
    for axis in axes:
        axis.axhline(1, color=".25", lw=1.2, label="Equal error")
        axis.axhline(.8, color=".55", lw=1, ls=":", label="20% target")
        axis.grid(color=".9", lw=.6)
        axis.set_ylim(bottom=0)
    axes[0].set(title="Fixed first frame at 0.25 s", xlabel="Stress noise SD (Pa)",
                ylabel="Ramp / step arm-recovery RMSE")
    axes[1].set(title="Fixed stress noise at 300 Pa", xlabel="First frame after ramp (s)")
    axes[0].legend(fontsize=8, ncol=2, loc="lower right")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def export(out, plot=False):
    out.mkdir(exist_ok=True, parents=True)
    thresholds, rows, curves = [], [], []
    for cell, (actual, scale) in enumerate(CELLS):
        reported = actual * scale
        base = risk_terms(.25, actual, reported)
        thresholds.append([cell, actual, reported, *base[0], *base[1],
                           *(threshold_noise(base, t) for t in (.8, 1.)),
                           *(threshold_delay(actual, reported, t) for t in (.8, 1.))])
        noise_curve, delay_curve = [], []
        for n in range(0, 3001, 25):
            step, ramp = rmse(base, n)
            noise_curve.append((n, ramp / step))
            rows.append([cell, actual, reported, "noise", .25, n, step, ramp, ramp / step])
        for t in np.linspace(.1, 1.5, 141):
            step, ramp = rmse(risk_terms(t, actual, reported), 300)
            delay_curve.append((t, ramp / step))
            rows.append([cell, actual, reported, "delay", t, 300, step, ramp, ramp / step])
        curves.append((noise_curve, delay_curve))
    save_csv(out / "thresholds.csv",
             ["cell", "actual_s", "reported_s", "step_bias_squared", "step_var_per_pa2",
              "ramp_bias_squared", "ramp_var_per_pa2", "noise_at_ratio_0.8_pa", "noise_at_parity_pa",
              "first_frame_at_ratio_0.8_s", "first_frame_at_parity_s"], thresholds)
    save_csv(out / "sensitivity.csv", ["cell", "actual_s", "reported_s", "varying", "first_s",
                                      "noise_pa", "step_rmse", "ramp_rmse", "ratio"], rows)
    if plot:
        render(out / "sensitivity.png", curves)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--plot", action="store_true", help="also render the figure (Matplotlib required)")
    args = cli.parse_args()
    export(args.out, args.plot)
