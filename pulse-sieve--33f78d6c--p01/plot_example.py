"""Render the half-day lattice counterexample. Optional Matplotlib 3.10.8."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pulse import GRID, spectra, window_power


def render(output):
    example = Path(__file__).parent / "examples" / "half_day_lattice.csv"
    rows = np.genfromtxt(example, delimiter=",", names=True)
    t, y = rows["time_days"], rows["value"]
    power = spectra(t, y)["floating_ls"]
    window = [window_power(t, f) for f in GRID]
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.7), sharex=True, layout="constrained")
    for ax, values, color, label in zip(axes, (power, window), ("#0e6571", "#95521b"),
                                        ("Floating-mean power", "Sampling-window power")):
        ax.plot(GRID, values, color=color, lw=1.6)
        ax.set(ylabel=label, xlim=(GRID[0], GRID[-1]), ylim=(-.04, 1.16), yticks=(0, .5, 1))
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    for f, pos, label in ((.72, (.18, .94), "0.72 • injected"), (1.28, (1.55, .94), "1.28 • alias")):
        axes[0].annotate(label, (f, 1.), xytext=pos, color="#14454a",
                         arrowprops={"arrowstyle": "-", "color": "#586466"})
    axes[1].annotate("2/day • power 1", (2, 1), xytext=(1.38, .91),
                     arrowprops={"arrowstyle": "-", "color": "#735e4e"})
    axes[1].annotate("1/day • power ≈ 0", (1, 0), xytext=(.52, .57),
                     arrowprops={"arrowstyle": "-", "color": "#735e4e"})
    axes[1].set_xlabel("Frequency (cycles per day)")
    fig.suptitle("A weak daily window can hide an exact half-day alias", weight="bold")
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
