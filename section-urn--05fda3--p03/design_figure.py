"""Render the two types of uncertainty reported by the registered design study."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def render(folder):
    exact = rows(folder/"exact.csv")
    counts = rows(folder/"finite-summary.csv")
    fig, (left,right) = plt.subplots(1,2,figsize=(10.2,4.5),layout="constrained")
    colors = ["#007369","#a94c32"]
    for si, color in enumerate(colors):
        part = [r for r in exact if r["scenario"] == str(si) and r["cut"]]
        part.sort(key=lambda r:float(r["cut"]))
        left.plot([float(r["cut"]) for r in part], [float(r["gain"]) for r in part],
                  marker=["o","s"][si],color=color,label=f"Scenario {si+1}")
    left.set(xlabel="Added section-radius boundary", ylabel="Reduction in exact range width",
             title="One additional boundary",ylim=(-.035,.82))
    left.set_xticks([1,1.15,1.4,1.7,2.5],["1","1.15","1.4","1.7","2.5"])
    left.legend(frameon=False)
    labels=["Base","Add 1.4","Add 1","Add 2.5"]
    x=np.arange(4)
    for j,(n, color) in enumerate(zip(["200","2000"], colors)):
        y=[float(r["mean_width"]) for r in counts if r["n"]==n]
        right.bar(x + (j-.5)*.36,y,.34,color=color,label=f"n = {n}")
    right.set(xticks=x,xticklabels=labels,ylabel="Mean DKW range width",ylim=(0,1.13),
              title="Same circles, four readouts")
    right.legend(frameon=False,ncol=2,loc="upper center")
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(folder/"one-cut.png",dpi=150)


if __name__=="__main__":
    render(Path("examples/design"))
