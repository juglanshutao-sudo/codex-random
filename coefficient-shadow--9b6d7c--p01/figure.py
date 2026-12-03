"""Render the supplied Moore-family sweep using Matplotlib (optional)."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def draw(folder, target):
    rows = read_rows(folder / "observations.csv")
    panels = read_rows(folder / "panels.csv")
    primes = [int(p) for p in panels[-1]["primes"].split()]
    n = min(24, int(panels[-1]["degrees"]))
    values = {(int(r["prime"]),int(r["degree"])): int(r["H1"]) for r in rows}
    matrix = [[values[p,d] for d in range(1,n+1)] for p in primes]
    dark, teal, paper = "#193536", "#167168", "#faf8f3"
    fig, axes = plt.subplots(2, 1, figsize=(9.3, 6.4), layout="constrained",
                             gridspec_kw={"height_ratios":[1,1.15]})
    fig.set_facecolor(paper)
    fig.suptitle("What a prime-field observation can distinguish",
                 color=dark, fontsize=19, fontweight="bold")
    first, second = axes
    for ax in axes:
        ax.set_facecolor(paper)
        ax.tick_params(length=0, colors=dark, labelsize=9)
        for spine in ax.spines.values():
            spine.set_visible(False)
    first.imshow(matrix, aspect="auto", interpolation="nearest", vmin=0, vmax=1,
                 cmap=ListedColormap(["#e8e6dd",teal]))
    first.set_xticks(range(n), range(1, n+1))
    first.set_yticks(range(len(primes)), [f"p = {p}" for p in primes])
    first.set_xticks([i-.5 for i in range(1,n)], minor=True)
    first.set_yticks([i-.5 for i in range(1,len(primes))], minor=True)
    first.tick_params(which="minor", length=0)
    first.grid(which="minor", color=paper, linewidth=1.5)
    first.set_xlabel("Attaching degree d", color=dark)
    first.set_title("Dark cells have dim H₁ = dim H₂ = 1. Pale cells have both dimensions 0.",
                    loc="left", fontsize=11, color=dark)
    pairs = [int(r["collision_pairs"]) for r in panels]
    labels = ["{"+r["primes"].replace(" ", ", ")+"}" for r in panels]
    bars = second.barh(range(len(panels)), pairs, color=teal, height=.57)
    second.set_yticks(range(len(labels)), labels)
    second.invert_yaxis()
    second.set_xlim(0,max(1,max(pairs)*1.2))
    second.bar_label(bars, fmt="{:,.0f}", padding=5, color=dark)
    second.set_xlabel("Pairs with equal dimensions in every measured degree and field", color=dark)
    second.set_title(f"Indistinguishable pairs among {int(panels[-1]['all_pairs']):,} distinct pairs"
                     f"   ·   d = 1…{panels[-1]['degrees']}", loc="left", color=dark, fontsize=12)
    fig.savefig(target, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    draw(args.folder, args.target)
