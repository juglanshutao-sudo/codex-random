"""Redraw the decision-cost comparison from generated V3 CSVs."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent/"evidence/v3")
args = parser.parse_args()
with (args.dir/"repriced-summary.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream) if r["method"]=="exposure" and float(r["fee"])<=.5]
fig,axes = plt.subplots(2,2,figsize=(9.4,6),sharex=True)
for j,group in enumerate(["A_to_B","B_to_A"]):
    axes[0,j].set_title("A often accepts B" if j==0 else "B often accepts A",loc="left",fontweight="bold")
    for policy,color,style in [("frozen","#b85f3c","--"),("reoptimized","#006c69","-")]:
        series = sorted((r for r in rows if r["regime"]==group and r["policy"]==policy),key=lambda r:float(r["fee"]))
        x = [float(r["fee"]) for r in series]
        for ax,col in [(axes[0,j],"saving"),(axes[1,j],"first_fill")]:
            ax.plot(x,[float(r[col]) for r in series],style,color=color,marker="o",
                    label="Orders frozen" if policy=="frozen" else "Orders reoptimized")
        axes[0,j].fill_between(x,[float(r["lo95"]) for r in series],[float(r["hi95"]) for r in series],
                               color=color,alpha=.13)
    axes[0,j].axhline(0,color="#777",linewidth=.7)
    axes[1,j].yaxis.set_major_formatter(mtick.PercentFormatter(1,decimals=0))
    axes[1,j].set_xlabel("Cost per accepted replacement")
    axes[1,j].set_xticks([0,.1,.25,.5])
for ax in axes.flat:
    ax.grid(axis="y",alpha=.14)
    ax.spines[["right","top"]].set_visible(False)
axes[0,0].set_ylabel("Daily cost saved vs. sales-only")
axes[1,0].set_ylabel("First choices fulfilled")
fig.suptitle("Does a cheaper order still serve first choices?",x=.06,ha="left",fontsize=15,fontweight="bold")
fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper right",bbox_to_anchor=(.98,1.0),ncol=1,frameon=False)
fig.subplots_adjust(left=.11,right=.97,top=.82,bottom=.17,hspace=.19,wspace=.24)
fig.text(.055,.045,"40 paired replications per direction. Bands show 95% bootstrap intervals. Higher fees (1–4) appear in the CSV.",fontsize=9)
fig.savefig(args.dir/"service-cost.png",dpi=155,facecolor="white")
