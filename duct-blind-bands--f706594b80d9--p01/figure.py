"""Draw the registered study's absorber comparison directly from its CSV."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from model import METHODS


def draw(directory):
    with (directory / "frequencies.csv").open() as f:
        all_rows = [r for r in csv.DictReader(f) if r["errors"] == "combined" and r["termination"] == "absorber"]
    colors = ("#A64225", "#226192", "#087465")
    labels = ("Fixed pair", "Best pair", "All three (LS)")
    fig, axes = plt.subplots(2, 1, figsize=(9.3, 6.5), sharex=True, sharey=True)
    fig.subplots_adjust(left=.105, right=.97, top=.80, bottom=.13, hspace=.44)
    fig.text(.105,.95,"When does a third probe recover the reflection?", fontsize=19, weight="bold")
    fig.text(.105,.90,"Absorbing termination   ·   fixed calibration mismatch + pressure noise   ·   36 paired seeds",
             fontsize=10, color="#344b56")
    for ax, layout, title in zip(axes, ("staggered", "uniform"),
                                 ("Unequal spacing   /   32, 82, 119 mm", "Equal spacing   /   32, 82, 132 mm")):
        ax.set_title(title, loc="left", fontsize=11)
        ax.axhline(.05, color="#59656d", linestyle="--", linewidth=.9)
        for method, color, name in zip(METHODS, colors, labels):
            rows = [r for r in all_rows if r["layout"] == layout and r["method"] == method]
            if not rows:
                raise ValueError("Figure requires the registered absorber and two registered layouts")
            x = np.array([float(r["frequency_hz"]) / 1000 for r in rows])
            y = np.array([float(r["Rerr_p95"]) for r in rows])
            mask = np.isfinite(y)
            ax.plot(x, np.where(mask, y, np.nan), label=name, color=color, lw=1.6)
            if method == "fixed":
                for null in x[~mask]:
                    ax.axvline(null, lw=.8, color="#77675f", linestyle=":")
                    ax.text(null-.035, .57, f"{null:.2f}", color="#61544d", fontsize=8, ha="right")
        ax.set_yscale("log")
        ax.set_ylim(.008,.8)
        ax.set_yticks([.01,.05,.2,.6], ["0.01","0.05","0.2","0.6"])
        ax.set_ylabel("95th percentile\nabsolute R error", fontsize=9)
        ax.grid(axis="y", alpha=.15)
        ax.spines[["top", "right"]].set_visible(False)
    handles = [Line2D([0],[0],color=c,lw=2,label=n) for c,n in zip(colors,labels)]
    handles.append(Line2D([0],[0],color="#59656d",lw=1,ls="--",label="Acceptance limit"))
    fig.legend(handles=handles,loc="upper left",bbox_to_anchor=(.097,.958-0.073),ncol=4,frameon=False,fontsize=9)
    axes[-1].set_xlabel("Frequency (kHz)")
    fig.text(.105,.031,"Vertical dotted lines mark exact fixed-pair nulls. A break in a curve denotes rank loss.",
             fontsize=9,color="#344b56")
    fig.savefig(directory / "blind-bands.png",dpi=160,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,nargs="?", default=Path("results"))
    draw(parser.parse_args().directory)
