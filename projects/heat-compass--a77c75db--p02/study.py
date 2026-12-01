"""Fixed protocols and CSV/figure generation for Heat Compass."""
import csv
import math
from pathlib import Path

import numpy as np

from heat_compass import METHODS, advance, cosine, simulate, tuned_ratio


def save_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sweep(name, modes, n0, s0, ratio):
    rows = []
    for method in METHODS:
        previous = None
        for level in range(3):
            row = simulate(n0*2**level, ratio, s0*4**level, modes, method)
            order = "" if previous is None else math.log2(previous/row["relative_rms"])
            rows.append(dict(field=name, **row, order=order))
            previous = row["relative_rms"]
    return rows


def convergence():
    rows = []
    for ratio in (1/24, 1/12, 1/6):
        for name, modes in (("axis", [(1, 0, 1.)]), ("diagonal", [(1, 1, 1.)]),
                            ("mixed", [(1, 0, 1.), (1, 1, .5)])):
            rows.extend(sweep(name, modes, 24, round(24**2/(96*ratio)), ratio))
    return rows


def equal_radius():
    # Both vectors have length five and hence the same continuum decay.
    # One common T throughout this experiment, including exchanged tunings.
    # Use short last step only in no part of the protocol: integer counts for both ratios.
    # N=120 permits 337 and 625 steps within an accurately measurable decay range.
    rows = []
    for p, q in ((5, 0), (4, 3)):
        for ratio, steps in ((1/6, 337), (tuned_ratio(4, 3), 625)):
            # This sweep uses a direct real-space solver for every refinement.
            # Two grids suffice for this additional rotation check; V1 uses three.
            previous = None
            for n, count in ((120, steps), (240, 4*steps)):
                row = simulate(n, ratio, count, [(p, q, 1.)], "fd-forward")
                order = "" if previous is None else math.log2(previous/row["relative_rms"])
                rows.append(dict(field=f"{p},{q}", **row, order=order))
                previous = row["relative_rms"]
    return rows


def stability():
    n = 32
    checker = (-1.)**np.indices((n, n)).sum(axis=0)
    low = cosine(n, 1, 0)
    rows = []
    for ratio in (.24, .25, .26):
        for label, perturbation in (("checker", checker), ("low", low), ("seeded", low+1e-6*checker)):
            for method in ("fd-forward", "spectral-backward"):
                field = 2 + perturbation
                initial_mean = field.mean()
                for step in range(81):
                    rows.append(dict(field=label, method=method, n=n, ratio=ratio, step=step,
                                     time=step*ratio/n**2,
                                     checker_amplitude=float(np.mean((field-2)*checker)),
                                     low_amplitude=float(2*np.mean((field-2)*low)),
                                     fluctuation_rms=float(np.mean((field-2)**2)**.5),
                                     mass_drift=abs(field.mean()-initial_mean)))
                    if step < 80:
                        field, _ = advance(field, method, ratio, 1)
    return rows


def make_figure(path, rows, boundary, rotations):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.1), layout="constrained")
    styles = {"axis": ("#2166ac", "o"), "diagonal": ("#bf501e", "s")}
    for field_name, (color, marker) in styles.items():
        for ratio, line, label in ((1/6, "-", "1/6"), (1/12, "--", "1/12")):
            subset = [r for r in rows if r["field"] == field_name and r["ratio"] == ratio and r["method"] == "fd-forward"]
            axes[0].loglog([r["n"] for r in subset], [r["first_mode_error"] for r in subset], line,
                           color=color, marker=marker, label=f"{field_name}, {label}")
    axes[0].set(title="A   Low-frequency decay", xlabel="Grid points per side", ylabel="Relative amplitude error",
                xticks=[24, 48, 96], xticklabels=["24", "48", "96"])
    axes[0].minorticks_off()
    axes[0].legend(fontsize=8)

    labels = ["(5,0)", "(4,3)"]
    for k, (r0, legend, color) in enumerate(((1/6, "axis tuning", "#2166ac"),
                                             (tuned_ratio(4, 3), "oblique tuning", "#bf501e"))):
        rates = [r["order"] for r in rotations if r["ratio"] == r0 and r["order"] != ""]
        axes[1].bar(np.arange(2)+(k-.5)*.32, rates, width=.32, color=color, label=legend)
    axes[1].set(title="B   Equal physical wavelength", xlabel="Wave vector", ylabel="Observed order, 120 to 240",
                xticks=[0, 1], xticklabels=labels, ylim=(0, 4.6))
    axes[1].legend(fontsize=8)

    for ratio, color in ((.24, "#2166ac"), (.25, "#50545b"), (.26, "#bf501e")):
        subset = [r for r in boundary if r["field"] == "checker" and r["method"] == "fd-forward" and r["ratio"] == ratio]
        axes[2].semilogy([r["step"] for r in subset], [abs(r["checker_amplitude"]) for r in subset],
                         color=color, label=f"r = {ratio:.2f}")
    axes[2].set(title="C   Checkerboard at the CFL limit", xlabel="Time step", ylabel="Absolute amplitude")
    axes[2].legend(fontsize=8)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=.2)
        axis.set_axisbelow(True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(output):
    output.mkdir(exist_ok=True, parents=True)
    rows = convergence()
    rotations = equal_radius()
    boundary = stability()
    save_csv(output/"convergence.csv", rows)
    save_csv(output/"equal_radius.csv", rotations)
    save_csv(output/"stability.csv", boundary)
    make_figure(output/"heat-compass.png", rows, boundary, rotations)
    print(f"{len(rows)} convergence cases, {len(rotations)} rotation cases, {len(boundary)} stability observations")
