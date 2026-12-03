"""Rebuild the paper figure from a completed case directory."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(folder, out):
    with (folder/"trace.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    s = json.loads((folder/"summary.json").read_text(encoding="utf-8"))
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.spines.left": False,
                         "axes.edgecolor": "#a9b6b0", "text.color": "#1b302b", "axes.labelcolor": "#273d36"})
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.45), sharey=True)
    fig.patch.set_facecolor("#f8f8f2")
    fig.subplots_adjust(top=.72, bottom=.22, left=.08, right=.965, wspace=.20)
    fig.text(.08, .89, "When can a cavity iteration stop?", fontsize=22, weight="bold")
    fig.text(.08, .81, f"{s['patches']} diffuse patches    /    max transfer row sum {s['q']:.4g}"
                       f"    /    absolute target {s['target']:.1e}", color="#50615b")
    for ax, method, title in zip(axes, ["plain", "anderson"], ["Ordinary iteration", "Anderson mixing"]):
        ax.set_facecolor("#f8f8f2")
        tr = [r for r in rows if r["method"] == method]
        x = [int(r["products"]) for r in tr]
        exact = all(r["error_inf"] for r in tr)
        styles = [("bound_inf", "Residual bound", "#8e9790", ":", 1.6),
                  ("residual_inf", "Residual", "#bc6b39", "--", 1.7),
                  ("error_inf" if exact else "error_upper", "True error" if exact else "Certified error ceiling", "#14695e", "-", 2.5)]
        for field, label, color, ls, width in styles:
            y = np.array([float(r[field]) for r in tr])
            ax.plot(x, np.where(y>0, y, np.nan), label=label, color=color, ls=ls, lw=width)
        ax.axhline(s["target"], color="#525766", lw=.9, alpha=.8)
        ax.set_yscale("log")
        ax.set_title(title, loc="left", fontsize=13, weight="bold", pad=10)
        ax.set_xlabel("Charged transfer products")
        ax.grid(axis="y", color="#d7dcd4", linewidth=.7)
        ax.tick_params(axis="both", colors="#516159", length=2)
        ax.set_xlim(1, max(2, s["budget"]))
    axes[0].set_ylabel("Absolute magnitude  ·  log scale")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], loc="lower left", ncol=3, frameon=False,
               bbox_to_anchor=(.07, .038), handlelength=2.3)
    fig.text(.965, .07, "Horizontal rule = target   ·   zeros omitted", color="#53655a",
             ha="right", fontsize=9)
    fig.savefig(out, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.run, args.output)
