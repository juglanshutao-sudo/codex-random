"""Render the scientific figure from exported fractions. Requires matplotlib."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def render(data, output):
    with (data/"pmf.csv").open() as f:
        pmf = list(csv.DictReader(f))
    with (data/"summary.csv").open() as f:
        summary = {r["case"]:r for r in csv.DictReader(f)}
    fig, (left,right) = plt.subplots(1, 2, figsize=(10.4,4.0), width_ratios=(1.4,1))
    fig.subplots_adjust(top=.78,bottom=.19,left=.08,right=.96,wspace=.33)
    fig.suptitle("Catchability across two visits", x=.065, y=.99, ha="left", fontsize=19)
    fig.text(.066,.86,"Closed population of 24   •   12 individuals per stratum   •   8 draws per visit",color="#3d4b54")
    cases = [("uniform","Uniform","#435a70"),("aligned","Aligned","#9a4527"),("opposed","Opposed","#147665")]
    for key, label, color in cases:
        xs = [r for r in pmf if r["case"]==key]
        left.plot([int(r["overlap"]) for r in xs], [float(Fraction(r["probability"])) for r in xs],
                  color=color, marker="o", markersize=4, label=label)
    left.set(xlabel="Recaptured individuals",ylabel="Probability",xticks=range(9),ylim=(0,.43))
    left.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    left.legend(frameon=False,fontsize=8)
    right.axvline(0,color="#59656d",linewidth=.8)
    for i,(key,label,color) in enumerate(cases):
        bias = float(Fraction(summary[key]["chap_bias_all"]))
        right.hlines(i,min(0,bias),max(0,bias),color=color,linewidth=2)
        right.plot(bias,i,"o",color=color)
        right.annotate(f"{bias:+.2f}",(bias,i),xytext=(0,8),textcoords="offset points",ha="center",fontsize=9)
    right.set(yticks=[0,1,2],yticklabels=[s[1] for s in cases],xlabel="Chapman mean error (individuals)",
              xlim=(-10,18),ylim=(2.55,-.65))
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",linewidth=.5,alpha=.25)
    fig.savefig(output,dpi=150,metadata={"Software":"overlap-census"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    render(args.data, args.output)
