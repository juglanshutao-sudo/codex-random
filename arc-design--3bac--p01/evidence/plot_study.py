"""Generate the study figure from the recorded summary and local sensitivity model."""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from design_information import predict


def main():
    with (ROOT/"evidence/registered/summary.csv").open() as f:
        rows = list(csv.DictReader(f))
    plt.rcParams.update({"font.size":10,"axes.spines.right":False,"axes.spines.top":False})
    fig, axes = plt.subplots(1,2,figsize=(10,4.4), layout="constrained")
    colors = ["#23626a","#b04c30","#726399"]
    for scenario, color, label, marker in zip(("ideal","site","placement"),colors,
            ("Touch noise only","Shared site offset","Placement jitter"),("o","s","^")):
        cells = [r for r in rows if r["scenario"] == scenario]
        axes[0].plot([float(r["aperture"]) for r in cells],[float(r["loss_ratio"]) for r in cells],
                     marker=marker, color=color, label=label, lw=2)
    axes[0].axhline(1,color="#777777",ls=":",lw=1.5)
    axes[0].set(xticks=[30,60,120], xlabel="Nominal aperture (degrees)",
                ylabel="Mean capped loss, three sites / uniform",
                title="Observed radius error by sampling plan")
    axes[0].legend(frameon=False,fontsize=9,loc="center right")
    tau = np.linspace(0,.007,100)
    predicted = [predict(60,32,.005,t) for t in tau]
    for plan, label, color in (("uniform","Uniform","#444444"),("three","Three sites","#23626a")):
        axes[1].plot(100*tau,[100*r[plan+"_relative_sd"] for r in predicted],
                     label=label,color=color,lw=2)
    cross_percent=100*predicted[0]["crossover_site_sd_over_radius"]
    axes[1].axvline(cross_percent,color="#777777",ls=":",lw=1.5)
    axes[1].text(cross_percent+.012,5.0,f"Crossing at {cross_percent:.3f}%",fontsize=9)
    axes[1].set(xlabel="Site-shared radial SD (% of radius)",
                ylabel="Predicted radius SD (% of radius)",
                title="Linearized uncertainty at 60°")
    axes[1].legend(frameon=False,fontsize=9,loc="lower right")
    for ax in axes:
        ax.grid(axis="y",color="#dddddd",lw=.6)
        ax.set_axisbelow(True)
    fig.savefig(ROOT/"evidence/design-study.png",dpi=150)


if __name__ == "__main__":
    main()
