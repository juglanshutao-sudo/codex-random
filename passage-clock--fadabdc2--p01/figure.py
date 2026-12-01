"""Render the registered case summaries as a static scientific figure."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def render(source, target):
    with source.open() as stream:
        rows = list(csv.DictReader(stream))
    positions = list(range(len(rows)))
    with plt.rc_context({"svg.hashsalt":"passage-clock", "svg.fonttype":"none",
                         "font.size":10, "axes.spines.top":False, "axes.spines.right":False}):
        fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
        frac = [int(r["zero_batches"])/int(r["batches"]) for r in rows]
        left.hlines(positions, [float(r["zero_ci_lo"]) for r in rows],
                    [float(r["zero_ci_hi"]) for r in rows], color="#328579", lw=2)
        left.plot(frac, positions, "o", color="#167264", label="Observed, 95% Wilson interval")
        left.plot([float(r["predicted_zero"]) for r in rows],positions, "|",
                  color="#ba4a17", markersize=15, mew=2,label="Predicted")
        batch_sizes = {int(r["paths"]) // int(r["batches"]) for r in rows}
        description = f"{batch_sizes.pop()}-path batches" if len(batch_sizes) == 1 else "batches"
        left.set(xlabel=f"Share of {description} with zero upper hits", xlim=(-0.04,1.04))
        left.xaxis.set_major_formatter(PercentFormatter(1))
        right.plot([float(r["mean_t"]) for r in rows], positions, "o",
                   color="#354b89", label="Either boundary")
        right.plot([float(r["upper_t"]) for r in rows], positions, "D",
                   color="#b77617", label="Given upper absorption")
        right.set(xlabel="Exact mean duration (steps)")
        left.set_yticks(positions,[r["case"] for r in rows])
        left.invert_yaxis()
        for ax in (left,right):
            ax.grid(axis="x",color="#e4e7e9")
            ax.set_axisbelow(True)
            ax.legend(loc="upper left",bbox_to_anchor=(0,-0.19),frameon=False,fontsize=9)
        fig.subplots_adjust(left=.17,right=.98,bottom=.24,top=.90,wspace=.16)
        fig.suptitle("Endpoint visibility and first-passage duration",fontsize=15,weight="bold")
        fig.savefig(target,metadata={"Date":None})
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path("evidence/summary.csv"))
    parser.add_argument("--out",type=Path,default=Path("evidence/first-passage.svg"))
    args = parser.parse_args()
    render(args.source,args.out)
