"""Optional: render the V1 comparison from its CSV and board files."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from rook import analyze, parse_board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("histogram", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.histogram.open() as stream:
        hist = {int(r["legal"]): int(r["boards"]) for r in csv.DictReader(stream)
                if r["n"] == "4" and r["forbidden_cells"] == "8"}
    fig = plt.figure(figsize=(10,4.6), facecolor="#f8f6f0", layout="constrained")
    layout = fig.add_gridspec(1,3, width_ratios=[1,1,2])
    for i, (name,title) in enumerate([("cycle","Single cycle"),("blocks","Two blocks")]):
        ax = fig.add_subplot(layout[0,i])
        board = parse_board(Path(__file__).parent / "examples" / (name+".board"))
        ax.imshow([[(r>>j)&1 for j in range(4)] for r in board],
                  cmap=ListedColormap(["#fffdf7","#14625f"]),vmin=0,vmax=1)
        ax.set_xticks([-.5,.5,1.5,2.5,3.5],minor=True)
        ax.set_yticks([-.5,.5,1.5,2.5,3.5],minor=True)
        for edge in [-.5,.5,1.5,2.5,3.5]:
            ax.axhline(edge, color="#a9b7ae", linewidth=.7)
            ax.axvline(edge, color="#a9b7ae", linewidth=.7)
        ax.tick_params(which="both",bottom=False,left=False,labelbottom=False,labelleft=False)
        ax.set_title(title, loc="left", fontsize=13)
        result=analyze(board)
        ax.set_xlabel(f"{result['legal']} of 24 schedules",fontsize=11)
    ax = fig.add_subplot(layout[0,2])
    ax.set_facecolor("#f8f6f0")
    values = sorted(hist)
    bars = ax.bar(values,[hist[k] for k in values],color="#14625f",width=.65)
    ax.bar_label(bars,fmt="{:,.0f}",padding=2)
    ax.set_ylim(0,max(hist.values())*1.18)
    ax.set_xticks(values)
    ax.set_xlabel("Legal schedules on one board")
    ax.set_ylabel("Number of labeled boards")
    ax.set_title("All 12,870 boards at this density",loc="left",fontsize=13)
    ax.spines[["right","top"]].set_visible(False)
    fig.suptitle("Eight forbidden cells on a 4 × 4 board",fontsize=19)
    fig.supxlabel("Shaded squares forbid an assignment. Both illustrated boards have two in each row and column.",fontsize=10)
    fig.savefig(args.output,dpi=150)


if __name__ == "__main__":
    main()
