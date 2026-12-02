"""Optional figure generation using the same seed and cases as the saved data."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiment import Case, LENGTH, acquire, align


def draw(path):
    fig, axes = plt.subplots(1, 3, figsize=(11.7, 3.75), sharex=True, sharey=True)
    colors = {"ground truth":"#24211d", "full":"#ae3b22", "r8":"#14737e"}
    cases = (Case("chirp",6,.12,0), Case("chirp",18,0,0), Case("flat",18,0,0))
    names = ("Within the band", "Drift beyond the band", "Identical, flat readings")
    t = list(range(LENGTH))
    for index, (ax, case, name) in enumerate(zip(axes, cases, names)):
        ref, query, truth = acquire(case)
        ax.axhspan(-8,8,color="#e4f1ee",label="r = 8 search band")
        ax.axhline(0, color="#97938d", lw=.7)
        if case.signal == "flat":
            other_truth = acquire(Case("flat",18,0,1))[2]
            ax.plot(t, [p-j for j,p in enumerate(other_truth)], "--", color="#59534b", lw=1.6,
                    label="opposite truth")
        for name_, values in [("ground truth",truth),("full",align(ref,query,"full").reference_times(LENGTH)),
                              ("r8",align(ref,query,"r8").reference_times(LENGTH))]:
            ax.plot(t,[p-j for j,p in enumerate(values)], color=colors[name_], lw=2 if name_=="ground truth" else 1.3,
                    linestyle="-" if name_ != "r8" else "--", label=name_)
        ax.set_title(name, loc="left", fontsize=12, fontweight="bold")
        ax.set_xlabel("Query sample")
        ax.set_xlim(0,LENGTH-1)
        ax.set_ylim(-21,21)
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.18)
        if index == 0:
            ax.set_ylabel("Reference offset (samples)")
    handles, labels = axes[2].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False)
    fig.subplots_adjust(bottom=.27, top=.86, left=.065, right=.985,wspace=.17)
    fig.savefig(path, dpi=145, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    draw(parser.parse_args().output)
