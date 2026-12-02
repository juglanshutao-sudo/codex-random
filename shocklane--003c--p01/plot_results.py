"""Plot registered CSV evidence. Requires Matplotlib; study.py needs only Python."""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def draw(folder, target):
    rows = read(folder / "stationary-profile.csv")
    ratios = read(folder / "ratios.csv")
    fig, (ax, bar) = plt.subplots(1, 2, figsize=(10, 3.9), constrained_layout=True)
    palette = {"exact": "#152e3d", "unsplit": "#237c92", "near": "#c55023", "half": "#765b9f"}
    names = {"exact": "Exact", "unsplit": "Unsplit", "near": "0.1% split", "half": "50% split"}
    front = [row for row in rows if abs(float(row["xcenter"])) < 0.18]
    for key in ("exact", "unsplit", "near", "half"):
        ax.step([float(r["xcenter"]) for r in front], [float(r[key]) for r in front],
                where="mid", color=palette[key], label=names[key], lw=1.7,
                linestyle="--" if key == "half" else "-")
    ax.set(title="Stationary front after 40 macrosteps", xlabel="Road position x",
           ylabel="Normalized density", xlim=(-0.16, 0.16), ylim=(0.22, 0.78))
    ax.legend(frameon=False, fontsize=8)
    for shift, key, color, label in [(-0.17,"near_ratio",palette["near"],"0.1% split"),
                                     (0.17,"half_ratio",palette["half"],"50% split")]:
        bar.bar([i+shift for i in range(len(ratios))], [float(r[key]) for r in ratios],
                width=0.32, color=color, label=label)
    bar.axhline(1.25, linestyle=":", color="#4a5861", label="H2 threshold")
    bar.set(title="Terminal error relative to unsplit LF", xlabel="Grid cells",
            ylabel="L¹ error ratio", ylim=(0, 2.15))
    bar.set_xticks(range(len(ratios)), [r["n"] for r in ratios])
    bar.legend(frameon=False, fontsize=8)
    for panel in (ax, bar):
        panel.spines[["top", "right"]].set_visible(False)
    fig.savefig(target, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    draw(args.data, args.output)
