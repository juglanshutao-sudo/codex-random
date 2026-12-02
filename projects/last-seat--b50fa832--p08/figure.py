"""Render the two panels from saved observations. Requires matplotlib."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def render(src, dst):
    study = json.loads(src.read_text())
    fig, (a,b) = plt.subplots(1,2, figsize=(10.2,4.1), layout="constrained")
    fig.patch.set_facecolor("#fbfaf7")
    for ax in (a,b):
        ax.set_facecolor("#fbfaf7")
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(length=0)
        ax.grid(axis="x",alpha=.18)
        ax.set_axisbelow(True)
    families = ["grid","equal","near","skew"]
    labels = ["Triples (29,478)","Equal (140)","Near-equal (140)","Skewed (140)"]
    for y,family in enumerate(families):
        values = study["families"][family]
        start = 0
        for key,color,label in [("match","#1b665a","Matched"),("overestimate","#cb792c","Too large"),
                                ("same_state","#adaeb0","Same-state pair")]:
            width = values.get(key,0)/values["cases"]
            a.barh(y,width,left=start,height=.56,color=color,label=label if y==0 else None)
            start += width
    a.set(yticks=range(4),yticklabels=labels,xlim=(0,1),xlabel="Share of cases")
    a.invert_yaxis()
    a.xaxis.set_major_formatter(PercentFormatter(1))
    a.legend(loc="upper center",bbox_to_anchor=(.50,-.20),ncol=3,frameon=False,fontsize=8)
    a.set_title("Does the adjacent pair find the radius?",loc="left",fontsize=12)
    hist = study["radius_histogram"]["grid"]
    bins = sorted(map(int,hist))
    b.grid(False)
    b.grid(axis="y",alpha=.18)
    b.bar(bins,[hist[str(k)]/29478 for k in bins],color="#32678b",width=.75)
    b.set(xticks=bins,xlabel="Minimum people transferred",ylabel="Share of grid",ylim=(0,.62))
    b.yaxis.set_major_formatter(PercentFormatter(1))
    b.set_title("Smallest transfer in the triple grid",loc="left",fontsize=12)
    fig.savefig(dst,dpi=155)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study",type=Path,default=Path("evidence/study.json"))
    parser.add_argument("--out",type=Path,default=Path("evidence/study.png"))
    args = parser.parse_args()
    render(args.study,args.out)
