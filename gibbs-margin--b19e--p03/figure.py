"""Draw the K=31 step response and measured square-wave rise widths."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gibbs import METHODS, pulse_coefficients, synthesize, weights


def draw(tables, output):
    colors = {"dirichlet": "#14736c", "fejer": "#b64d24"}
    names = {"dirichlet": "Dirichlet", "fejer": "Fejér"}
    with (tables / "pulses.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream)
                if float(r["duty"]) == .5 and int(r["points"]) == 16384]
    fig, (wave, widths) = plt.subplots(1, 2, figsize=(9, 3.55), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.45, 1]})
    phase = np.linspace(-.065, .065, 2001)
    wave.plot([phase[0], 0, 0, phase[-1]], [0, 0, 1, 1], "--", color="#606060",
              linewidth=1.05, label="Unit step")
    for method in METHODS:
        coef = pulse_coefficients(.5, 31) * weights(method, 31)
        wave.plot(phase, synthesize(.5, coef, phase), color=colors[method],
                  linewidth=2, label=names[method])
        selected = [r for r in rows if r["method"] == method]
        widths.plot([int(r["budget"]) for r in selected], [float(r["width"]) for r in selected],
                    color=colors[method], marker="o", linewidth=2)
    wave.set(xlabel="Phase from rising edge (turns)", ylabel="Reconstruction",
             title="Step response at harmonic 31", ylim=(-.19, 1.24))
    wave.legend(frameon=False, fontsize=8, loc="lower right")
    widths.set(title="10–90% rise width", xlabel="Highest harmonic",
               ylabel="Width (turns)", xticks=[7, 15, 31, 63], ylim=(0, .148))
    for ax in (wave, widths):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
        ax.title.set_ha("left")
        ax.title.set_position((0, 1.0))
    fig.savefig(output, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table_directory", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    draw(args.table_directory, args.image)
