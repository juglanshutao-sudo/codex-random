"""Plot exported cell profiles and refinement trends from a registered run."""
import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def draw(data):
    cells = read_rows(data / "profiles.csv")
    cases = read_rows(data / "cases.csv")
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
    colors = {"exact": "#23232b", "upwind": "#b14c13", "minmod": "#00796b"}
    for col, shape in enumerate(("sine", "hat")):
        profiles = [row for row in cells if row["shape"] == shape]
        ax = axes[0, col]
        for key, color in colors.items():
            ax.plot([float(row["x"]) for row in profiles],
                    [float(row[key]) for row in profiles], color=color, label=key,
                    drawstyle="steps-mid", linestyle="--" if key == "exact" else "-")
        ax.set(xlabel="Position", ylabel="Cell average",
               title="Smooth cosine" if shape == "sine" else "Top hat")
        ax.legend(frameon=False, fontsize=9)
        ax = axes[1, col]
        for method in ("upwind", "minmod"):
            subset = [r for r in cases if r["method"] == method and r["shape"] == shape
                      and float(r["cfl"]) == .5]
            ns = sorted({int(r["cells"]) for r in subset})
            err = [median(float(r["l1"]) for r in subset if int(r["cells"]) == n) for n in ns]
            ax.loglog(ns, err, color=colors[method], marker="o", label=method)
        ax.set(xlabel="Grid cells", ylabel="Median L1 error")
        ax.set_xticks(ns, [str(n) for n in ns])
        ax.minorticks_off()
        ax.grid(visible=True, alpha=.25)
    fig.suptitle("Transport after 3/8 of a period at CFL 0.5\n"
                 "Profiles at 128 cells • Refinement over both directions and three phases",
                 fontsize=13)
    fig.savefig(data / "transport.png", dpi=160)
    plt.close(fig)


def draw_front(data):
    rows = [row for row in read_rows(data / "stress_profiles.csv") if row["shape"] == "hat"]
    x = [float(row["x"]) for row in rows]
    fig, (overview, front) = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    styles = [("upwind", "Upwind", "#b14c13", "-"), ("minmod", "Minmod", "#00796b", "-"),
              ("lax_wendroff", "Lax–Wendroff", "#6854a2", "-"),
              ("exact", "Exact cell average", "#242424", "--")]
    for ax in (overview, front):
        for key, label, color, line in styles:
            ax.step(x, [float(r[key]) for r in rows], where="mid", label=label,
                    color=color, lw=1.5, ls=line)
        ax.set_xlabel("Position")
        ax.grid(axis="y", alpha=.2)
    overview.set(title="Periodic profile", ylabel="Cell average", xlim=(0, 1))
    front.set(title="Rising edge across grid cells", xlim=(.79, .92))
    front.legend(fontsize=8, frameon=False)
    fig.suptitle("Transport of a top hat • 127 cells, leftward travel of 0.413 periods")
    fig.savefig(data / "front.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="directory written by wind.py benchmark")
    parser.add_argument("--stress", action="store_true", help="plot the stress.py reference comparison")
    args = parser.parse_args()
    if args.stress:
        draw_front(args.data)
    else:
        draw(args.data)
