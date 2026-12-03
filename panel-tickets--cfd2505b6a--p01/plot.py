"""Render a two-panel figure from the published case measurements (Matplotlib)."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT/"evidence"/"cases.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT/"evidence"/"opportunity.png")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.input.read_text().splitlines()]
    rows = [r for r in rows if r["case"] == "crossing"]
    at_two = next(r for r in rows if r["budget"] == 2)
    paper, ink, teal, gold = "#fbf8f0", "#263330", "#00675f", "#a44728"
    plt.rcParams.update({"font.size":11, "text.color":ink,"axes.labelcolor":ink,
                         "xtick.color":ink,"ytick.color":ink,"font.family":"DejaVu Sans"})
    fig, (left,right) = plt.subplots(1,2,figsize=(10.4,4.6),width_ratios=(1.5,1),facecolor=paper)
    fig.subplots_adjust(left=.085,right=.975,top=.82,bottom=.20,wspace=.29)
    for ax in [left,right]:
        ax.set_facecolor(paper)
        ax.spines[["top","right"]].set_visible(False)
        for side in ("bottom","left"):
            ax.spines[side].set_color("#b2b6ad")
        ax.tick_params(length=0,pad=5)
    xs = [r["budget"] for r in rows]
    ys = [float(Fraction(r["optimal"]["minimum"])) for r in rows]
    continuous = [float(Fraction(r["continuous"]["upper"])) for r in rows]
    left.plot(xs,continuous,color="#526474",linestyle=":",lw=2,label="Continuous optimum")
    left.plot(xs,ys,color=teal,marker="o",markersize=5,linewidth=2,label="Optimal ticket book")
    baseline = float(Fraction(at_two["uniform"]["minimum"]))
    left.axhline(baseline,color=gold,linestyle=(0,(4,3)),lw=1.6,label="Uniform over committees")
    left.set(xticks=[1,2,3,4,6,8,10,12],yticks=[0,.2,1/3,.5],ylim=(-.03,.555),
             xlabel="Number of equally likely tickets",ylabel="Lowest inclusion probability")
    left.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    left.set_title("Lowest chance by book size",loc="left",fontweight="bold",pad=13)
    left.legend(frameon=False,loc="lower right",fontsize=9)
    for i,p in enumerate(at_two["ids"]):
        u=float(Fraction(at_two["uniform"]["marginals"][p]))
        o=float(Fraction(at_two["optimal"]["marginals"][p]))
        right.plot([u,o],[i,i],color="#b6b8ad",lw=2)
        right.plot(u,i,marker="s",color=gold,ms=7,label="Uniform" if i==0 else None)
        right.plot(o,i,marker="o",color=teal,ms=7,label="Optimal" if i==0 else None)
    right.set(yticks=range(4),yticklabels=at_two["ids"],xticks=[1/3,.5,2/3],
              xticklabels=["1/3","1/2","2/3"],xlim=(.27,.74),ylim=(3.4,-.5),xlabel="Inclusion probability")
    right.set_title("Two-ticket book, by person",loc="left",fontweight="bold",pad=13)
    right.legend(ncol=2,frameon=False,loc="lower center",bbox_to_anchor=(.50,-.31),fontsize=9)
    fig.suptitle("One seat per district, at most one newcomer",x=.085,y=.975,ha="left",
                 fontsize=17,fontweight="bold")
    fig.savefig(args.output,dpi=165,facecolor=paper)
    plt.close(fig)


if __name__=="__main__":
    main()
