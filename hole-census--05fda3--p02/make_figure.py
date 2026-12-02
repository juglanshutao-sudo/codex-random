"""Optional publishing figure; the measuring CLI is standard-library only."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from census import measure
from experiment import example


def main():
    fig, axes = plt.subplots(1,3,figsize=(11.8,4.4),layout="constrained")
    fig.patch.set_facecolor("#faf9f4")
    fig.suptitle("What survives a lattice census?",x=0.03,ha="left",fontsize=21,fontweight="bold")
    choices = [("area-twin","Solid rectangle"), ("annulus","Square frame"),
               ("annulus-shifted-hole","Hole moved left")]
    colors = {"o":"#19736b","#":"#24384b","~":"#d8904e"}
    for ax, (name, title) in zip(axes, choices):
        rings = example(name)
        reading = measure(rings, True)
        for ring in rings:
            xs, ys = zip(*(ring+[ring[0]]))
            ax.plot(xs,ys,color=colors["#"],linewidth=1.6)
        for j,row in enumerate(reversed(reading.rows)):
            for i, mark in enumerate(row):
                if mark in colors:
                    ax.scatter(i,j,s=39 if mark=="~" else 17,
                               marker="x" if mark=="~" else "o",color=colors[mark],zorder=3)
        ax.set_title(title,loc="left",fontsize=14)
        ax.set_xlabel(f"A = {reading.area}    B = {reading.boundary}    I = {reading.interior}"
                      f"    h = {reading.report()['inferred_holes']}",loc="left",fontsize=11)
        ax.set(xlim=(-.7,8.7),ylim=(-.6,6.6),aspect="equal",facecolor="#faf9f4",
               xticks=[0,2,4,6,8],yticks=[0,2,4,6])
        ax.tick_params(length=0,labelsize=8,colors="#626961")
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.savefig(Path(__file__).parent/"demo"/"three-contours.png",dpi=150)


if __name__=="__main__":
    main()
