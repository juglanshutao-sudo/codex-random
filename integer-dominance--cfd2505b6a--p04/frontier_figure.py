"""从 V3 完整可行表与边界重绘双栏研究图。"""
import argparse
import csv
import json
from fractions import Fraction as Q
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def build(data, out):
    with (data/"attainable.csv").open() as source:
        points = [r for r in csv.DictReader(source) if r["scenario"]=="bend"]
    report = json.loads((data/"frontiers.json").read_text())["bend"]
    rows = report["boundaries"][0]["rows"]
    objectives = [(Q(r["minimum"]),Q(r["work"])) for r in rows]
    paper, ink, graphite = "#faf8f3","#172d31","#596c71"
    colors, markers = ["#23678a","#b14b21","#007364"],["s","D","o"]
    fig,(ax,bx) = plt.subplots(1,2,figsize=(11,5.8))
    fig.subplots_adjust(left=.077,right=.97,bottom=.18,top=.71,wspace=.29)
    fig.patch.set_facecolor(paper)
    for panel in (ax,bx):
        panel.set_facecolor(paper)
        panel.spines[["top","right"]].set_visible(False)
        panel.spines[["left","bottom"]].set_color("#bfc7c4")
        panel.tick_params(length=0,pad=7,colors=ink)
        panel.grid(axis="y",color="#c1c9c6",alpha=.55,lw=.7)
        panel.set_axisbelow(True)
    fig.text(.077,.91,"A frontier point that weights miss",fontsize=23,weight="bold",color=ink)
    fig.text(.078,.844,"Capacity (24, 18)    /    A needs (1, 2)    /    B needs (7, 5)    /    one piece per task",
             fontsize=11,color=graphite)
    ax.scatter([float(Q(r["minimum"])) for r in points],[float(Q(r["work"])) for r in points],
               s=23,c="#aeb9b4",zorder=2)
    for (f,w),c,m,offset in zip(objectives,colors,markers,[(7,0),(-55,8),(-46,-20)]):
        ax.scatter(float(f),float(w),color=c,marker=m,s=78,zorder=3)
        ax.annotate(f"({f}, {w})",(float(f),float(w)),xytext=offset,textcoords="offset points",
                    color=c,fontsize=10,weight="bold")
    ax.set_title("Every attainable objective pair",loc="left",fontsize=12,weight="bold",pad=13,color=ink)
    ax.set(xlim=(-.024,.49),ylim=(-.2,9.9),xticks=[0,.1,.2,.3,.4],yticks=[0,2,4,6,8],
           xlabel="Lower dominant share",ylabel="Original-task equivalents")
    ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    xs=[Q(x,10000) for x in range(2320,2681,2)]
    max_f,max_w=max(f for f,w in objectives),max(w for f,w in objectives)
    scores=[[x*f/max_f+(1-x)*w/max_w for x in xs] for f,w in objectives]
    maximum=[max(v) for v in zip(*scores)]
    for values,c,style,label in zip(scores,colors,["--","-","-."],["9 jobs","7 jobs","6 jobs"]):
        bx.plot(list(map(float,xs)),[float(best-value) for best,value in zip(maximum,values)],
                lw=2,c=c,ls=style,label=label)
    bx.scatter([.25],[1/384],s=50,c=colors[1],marker="D",zorder=4)
    bx.annotate("1/384",(0.25,1/384),xytext=(0,20),textcoords="offset points",ha="center",color=colors[1],fontsize=11,
                bbox={"facecolor":paper,"edgecolor":"none","pad":1.4})
    bx.set(xlim=(.232,.268),ylim=(-.0007,.025),xticks=[.235,.24,.245,.25,.255,.26,.265],
           yticks=[0,.005,.01,.015,.02],xlabel="Weight assigned to fairness",ylabel="Best score minus allocation score")
    bx.xaxis.set_major_formatter(PercentFormatter(1,decimals=1))
    bx.legend(frameon=False,ncol=3,loc="upper center",fontsize=9)
    bx.set_title("Zoom near the switch in preference",loc="left",fontsize=12,weight="bold",pad=13,color=ink)
    fig.text(.077,.039,"The seven-job point meets a 7/24 fairness floor. Its smallest gap to the best weighted score is 1/384, at a fairness weight of 1/4.",
             fontsize=9,color=graphite)
    fig.savefig(out,dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("evidence/v3"))
    p.add_argument("--out",type=Path,default=Path("evidence/v3/frontier.png"))
    args=p.parse_args()
    build(args.data,args.out)
