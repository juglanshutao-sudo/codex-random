"""Create a static research figure directly from the archived CSV measurements."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def plot(directory):
    isolated = read(directory/"isolated.csv")
    summary = read(directory/"summary.csv")
    matplotlib.rcParams.update({"font.size": 9, "svg.fonttype":"none", "svg.hashsalt":"windowbench-v1"})
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 6.2), layout="constrained")
    fig.suptitle("A flat amplitude response can hide nearby tones", weight="bold", fontsize=14)
    colors = {"rect":"#3b567c", "hann":"#00796b", "flat":"#a74618"}
    labels = {"rect":"Rectangular", "hann":"Hann", "flat":"Flat-top"}
    for name, color in colors.items():
        points = [r for r in isolated if r["window"]==name and r["fft_factor"]=="1"]
        axes[0,0].plot([float(r["offset_bins"]) for r in points],
                       [float(r["bias_db"]) for r in points], color=color, lw=2, label=labels[name])
    axes[0,0].set(xlabel="Fraction of one native bin", ylabel="Amplitude bias (dB)",
                  title="Single tone on the native grid")
    axes[0,0].legend(frameon=False, loc="lower left")
    for ax, level in zip([axes[0,1],axes[1,0],axes[1,1]], [0,-12,-30]):
        for name,color in colors.items():
            points = [r for r in summary if (r["window"],int(r["level_db"]),r["dip_threshold_db"]) ==
                      (name,level,"3")]
            spacings = [float(r["spacing"]) for r in points]
            percent = [100*int(r["pair_pass_null_fail"])/int(r["n"]) for r in points]
            ax.plot(spacings, percent, color=color, marker="o", markersize=3, lw=1.7)
        ax.set(title=f"Two tones, second tone {level} dB", xlabel="Separation (native bins)",
               ylabel="Pair-only passes (%)", ylim=(-5,105), yticks=[0,25,50,75,100])
    for ax in axes.flat:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", color="#dadcde", lw=.6)
        ax.set_axisbelow(True)
    fig.savefig(directory/"findings.svg", metadata={"Date":None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, default=Path("results"), nargs="?")
    plot(parser.parse_args().directory)
