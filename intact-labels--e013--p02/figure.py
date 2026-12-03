"""Draw the two cutoffs and marginal rejection rates from a saved summary."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot(source, output):
    data = json.loads(source.read_text())
    fig, axes = plt.subplots(1, 2, figsize=(9,4.6), sharey=True)
    vals = data["strata"]
    positions = list(range(len(vals)))
    upper = 1.10 * max(v[k][m]["ci95"][1] for v in vals for k in ("matched","nominal")
                       for m in ("cluster","person"))
    for ax, (key, title) in zip(axes, [("matched","Matched cutoff   p ≤ 2/70"), ("nominal","Conventional cutoff   p ≤ 0.05")]):
        for method, delta, color, marker, label in (
            ("cluster",-0.055,"#145878","o","Whole clusters"),
            ("person",0.055,"#b24e1c","s","Individuals")):
            rates = [v[key][method]["rate"] for v in vals]
            errors = [[v[key][method]["rate"] - v[key][method]["ci95"][0] for v in vals],
                      [v[key][method]["ci95"][1] - v[key][method]["rate"] for v in vals]]
            ax.errorbar([v+delta for v in positions], rates, yerr=errors, linestyle="none", marker=marker,
                        color=color, markersize=7, elinewidth=1.6, capsize=4, label=label)
        ax.set(title=title, xlabel="Within-cluster correlation", xticks=positions,
               xticklabels=[str(v["rho"]) for v in vals], xlim=(-.35,len(vals)-.65), ylim=(0,upper))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y",alpha=.24)
        ax.spines[["right","top"]].set_visible(False)
    axes[0].set_ylabel("False-positive rate")
    fig.suptitle("False positives under zero treatment effect",x=.075,ha="left",fontsize=16)
    axes[0].legend(loc="upper left",frameon=False)
    fig.text(.075,.025,f'{data["repetitions"]:,} trials per correlation  •  Points show rejection rates with 95% Wilson intervals.')
    fig.subplots_adjust(left=.085, right=.98, top=.8, bottom=.19,wspace=.14)
    fig.savefig(output,dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=Path("evidence/v1"))
    args = parser.parse_args()
    plot(args.folder/"summary.json",args.folder/"false-positives.png")
