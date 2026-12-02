"""Render the publication figure from summary.csv and the analytic test family."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from families import Case

BLUE, RED, BLACK, GRAY = "#21618c", "#b94728", "#17292f", "#5e6d70"


def draw(directory):
    with (directory/"summary.csv").open() as fh:
        rows=[r for r in csv.DictReader(fh) if r["split"]=="primary"]
    def val(method, d, cap, field):
        return float(next(r[field] for r in rows if r["method"]==method
                          and int(r["denominator"])==d and int(r["cap"])==cap))

    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":"#9ba7a7",
                        "axes.labelcolor":BLACK,"xtick.color":GRAY,"ytick.color":GRAY,
                        "text.color":BLACK,"axes.spines.top":False,"axes.spines.right":False})
    fig, axes=plt.subplots(1,3,figsize=(13.7,4.85),gridspec_kw=dict(width_ratios=[1,1.12,1.19]))
    fig.subplots_adjust(left=.065,right=.98,top=.70,bottom=.24,wspace=.39)
    fig.text(.065,.94,"When quadrature misses the peak",fontsize=22,weight="bold",ha="left")
    fig.text(.065,.875,"One-dimensional synthetic pulses   /   Absolute tolerance 0.01   /   Paired unknown locations",
             fontsize=11,color=GRAY)
    ax=axes[0]
    c=Case("figure","stress","triangle",1/128,(1/64,),False)
    x=[i/16384 for i in range(1025)]
    y=[c.function()(t) for t in x]
    ax.fill_between(x,y,color="#f6d7ca")
    ax.plot(x,y,color=RED,lw=2)
    ax.scatter([0,1/32,1/16],[0]*3,marker="o",s=40,facecolor="white",edgecolor=BLUE,
               lw=2,clip_on=False,zorder=4)
    ax.set_xticks([0,1/64,1/32,3/64,1/16],["0","1/64","1/32","3/64","1/16"])
    ax.set_xlim(0,1/16)
    ax.set_ylim(-9,290)
    ax.set_yticks([0,128,256])
    ax.set_xlabel("Location x  ·  zoom into the left edge")
    ax.set_ylabel("Function value")
    ax.text(.97,.76,"True area 1\nEstimate 0",transform=ax.transAxes,ha="right",color=RED)
    ax.set_title("A    A gap between scouts",loc="left",fontsize=12,weight="bold",pad=13)
    ax=axes[1]
    names=["plain","scout8","scout16","scout32","scout64"]
    for d,color,label in [(128,RED,"Width 1/128"),(64,BLUE,"Width 1/64")]:
        xs=list(range(5))
        ys=[val(m,d,129,"false_rate") for m in names]
        lo=[y-val(m,d,129,"false_low") for y,m in zip(ys,names)]
        hi=[val(m,d,129,"false_high")-y for y,m in zip(ys,names)]
        ax.errorbar(xs,ys,yerr=[lo,hi],fmt="o-",lw=1.7,capsize=3,ms=4,color=color,label=label)
    ax.set_xticks(range(5),["4","8","16","32","64"])
    ax.set_xlabel("Initial equal-width strata  ·  cap 129")
    ax.set_ylabel("False convergence")
    ax.legend(loc="lower left",frameon=False,fontsize=9)
    ax.set_title("B    More scouts, fewer false stops",loc="left",fontsize=12,weight="bold",pad=13)
    ax=axes[2]
    caps=(33,65,129,257)
    for method,label,color,style in [("force-plain","Forced plain",BLUE,"o-"),
                                     ("force-scout32","Forced scout",BLACK,"x--"),
                                     ("midpoint","Midpoint",RED,"s-"),
                                     ("stratified","Stratified","#447249","^:")]:
        ys=[sum(val(method,d,cap,"bad_rate") for d in (64,128))/2 for cap in caps]
        ax.plot(range(4),ys,style,color=color,linewidth=1.7,ms=5,label=label)
    ax.set_xticks(range(4),list(map(str,caps)))
    ax.set_xlabel("Actual function calls  ·  fixed-cost rules")
    ax.set_ylabel("Absolute error > 0.01")
    ax.legend(frameon=False,fontsize=8,ncol=2,loc="lower left",columnspacing=.7)
    ax.set_title("C    Accuracy at equal cost",loc="left",fontsize=12,weight="bold",pad=13)
    for ax in axes[1:]:
        ax.set_ylim(-.04,1.04)
        ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    for ax in axes:
        ax.grid(axis="y",color="#dce2df",linewidth=.65)
        ax.set_axisbelow(True)
    fig.text(.065,.075,"A  Open markers are sampled zeros.   B  1,000 centers per width; whiskers are 95% Wilson intervals."
             "   C  2,000 paired centers, two widths weighted equally.",fontsize=9,color=GRAY)
    fig.savefig(directory/"atlas.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence"))
    draw(parser.parse_args().out)
