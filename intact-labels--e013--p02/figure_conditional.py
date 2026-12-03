"""Compare the 50 fixed rho-zero arrays as their measurement resolution changes."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(folder):
    doc = json.loads((folder/"summary.json").read_text())
    titles = {"continuous":"Original continuous values","rounded":"Rounded to integers","binary":"Dichotomized at zero"}
    strata = [g for g in doc["strata"] if g["rho"] == 0 and g["form"] in titles]
    if len(strata) != 3:
        raise ValueError("Plot requires rho=0 and all three transforms.")
    n = len(doc["reps"])
    fig, axes = plt.subplots(1,3,figsize=(12,4.8),sharex=True,sharey=True)
    maximum = max(int(v) for g in strata for m in ("cluster","person")
                  for v in g["reject_sign_histogram"][m+"_matched"])
    xs = list(range(0,maximum+1,2))
    for ax, s in zip(axes,strata):
        for method,delta,color,label in (("cluster",-.34,"#145878","Whole clusters"),("person",.34,"#b24e1c","Individuals")):
            hist = s["reject_sign_histogram"][method+"_matched"]
            ax.bar([x+delta for x in xs],[hist.get(str(x),0) for x in xs],
                   color=color,width=.64,label=label)
        ax.set(title=titles[s["form"]],xticks=xs,ylim=(0,n*1.1))
        ax.set_axisbelow(True)
        ax.grid(axis="y",alpha=.2)
        ax.spines[["right","top"]].set_visible(False)
    axes[0].set_ylabel("Number of fixed outcome sets")
    fig.suptitle("How often can each fixed set reject?",x=.07,ha="left",fontsize=18)
    fig.text(.07,.88,f"{n} sets of 16 outcomes generated with zero within-cluster correlation. Matched cutoff p ≤ 2/70.")
    fig.text(.5,.07,"Number of rejecting assignments among the 70 possible whole-cluster assignments",ha="center")
    axes[-1].legend(loc="upper right",frameon=False)
    fig.subplots_adjust(left=.075,right=.98,bottom=.19,top=.74,wspace=.10)
    fig.savefig(folder/"conditional-counts.png",dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",nargs="?",type=Path,default=Path("evidence/v3"))
    render(ap.parse_args().folder)
