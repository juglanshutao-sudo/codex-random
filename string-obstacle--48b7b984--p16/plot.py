"""Render the spike profile and uniform-load sweep from the archived exact rows."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def numbers(text):
    return [float(Fraction(x)) for x in text.split()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    with args.table.open(encoding="utf-8",newline="") as f:
        rows = list(csv.DictReader(f))
    plt.rcParams.update({"font.size":10,"svg.fonttype":"none","svg.hashsalt":"obstacle-P16"})
    fig, axes = plt.subplots(1,2,figsize=(10.5,4.6),layout="constrained")
    fig.suptitle("Which posts carry the string?",fontsize=19,x=.05,ha="left",fontweight="bold")
    a,b = axes
    a.set_title("A   Zero downward load",loc="left")
    a.plot(range(5),numbers(rows[0]["envelope_u"]),color="#17645b",marker="o",label="Equilibrium")
    a.plot(range(5),numbers(rows[0]["clip_u"]),color="#9b441c",ls="--",marker="x",label="Pointwise clip")
    a.scatter([1,2,3],numbers(rows[0]["h"]),facecolors="none",edgecolors="#312c30",marker="s",s=95,label="Post tops",zorder=3)
    a.set(xlabel="Node index",ylabel="Height",xticks=range(5),ylim=(-.1,1.38))
    a.legend(loc="upper right",frameon=False)
    b.set_title("B   Uniform downward load on each node",loc="left")
    loads = [float(Fraction(r["level"])) for r in rows]
    for idx,color,style in zip(range(3),["#17645b","#674398","#2d6691"],["-","--",":"]):
        b.plot(loads,[numbers(r["envelope_r"])[idx] for r in rows],style,marker=".",color=color,label=f"Post {idx+1}")
    b.plot(loads,[numbers(r["clip_r"])[1] for r in rows],color="#9b441c",ls="-.",label="Post 2, clip")
    b.axhline(0,color="#565656",lw=.7,zorder=0)
    b.set(xlabel="Downward load per interior node",ylabel="Upward reaction")
    b.legend(frameon=False)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.18)
        ax.yaxis.set_major_locator(MaxNLocator(6))
    fig.savefig(args.output,metadata={"Date":None})
    plt.close(fig)


if __name__=="__main__":
    main()
