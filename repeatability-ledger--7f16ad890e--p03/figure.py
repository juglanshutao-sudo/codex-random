"""Plot endpoint-CI coverage, independent cluster count and Monte Carlo uncertainty."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from agreement import ENDPOINTS, METHODS

CASES = ("iid","single","balanced","uneven","informative","duplicates")
LABELS = ("Independent rows  ·  48 × 5","One pair per part  ·  48 × 1",
          "Correlated repeats  ·  48 × 5","Independent repeat count  ·  48 × 2/8",
          "Bias-linked repeat count  ·  96 × 2/8","Perfect copies  ·  8 × 10")
COLORS = ("#a64030","#30668c","#247665")
NAMES = ("Rows, independent CI","Rows, cluster bootstrap","Equal parts, cluster bootstrap")
MARKERS = ("o","s","D")


def figure(source, output):
    with source.open() as file:
        rows = {(r["scenario"],r["method"],r["endpoint"]):r for r in csv.DictReader(file) if r["seed"]=="all"}
    fig, axes = plt.subplots(1,2,figsize=(12.4,5.8),sharey=True)
    fig.subplots_adjust(left=.285,right=.98,top=.76,bottom=.22,wspace=.095)
    for ax,end in zip(axes,ENDPOINTS):
        ax.axvspan(.93,.97,color="#efefe9",zorder=0)
        ax.axvline(.95,color="#484941",ls="--",lw=1,zorder=1)
        for k, method in enumerate(METHODS):
            y = np.arange(len(CASES)) + (k-1)*.18
            x = [float(rows[(case,method,end)]["coverage"]) for case in CASES]
            err = [1.96*float(rows[(case,method,end)]["mcse"]) for case in CASES]
            ax.errorbar(x,y,xerr=err,fmt=MARKERS[k],color=COLORS[k],ms=5,
                        lw=1.5,capsize=2,label=NAMES[k],zorder=2)
        ax.set_xlim(-.025,1.035)
        ax.set_xticks([0,.25,.50,.75,1.0],["0%","25%","50%","75%","100%"])
        ax.set_title(end.capitalize()+" limit",loc="left",fontsize=12,weight="bold")
        ax.grid(axis="y",color="#e6e7e4",lw=.8)
        ax.spines[["top","left","right"]].set_visible(False)
        ax.tick_params(axis="y",length=0)
    axes[0].set_yticks(range(len(CASES)),LABELS)
    axes[0].invert_yaxis()
    fig.text(.025,.93,"Do 95% intervals contain the true agreement limit?",fontsize=19,weight="bold")
    total = next(iter(rows.values()))["trials"]
    fig.text(.025,.87,f"Synthetic paired instruments  /  {int(total):,} independent experiments per design  /  separate endpoint coverage",fontsize=11)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower left",bbox_to_anchor=(.018,.08),
               frameon=False,ncol=3,fontsize=9)
    fig.text(.025,.045,"Whiskers show ±1.96 Monte Carlo standard errors. Dashed line marks nominal 95%.",fontsize=9,color="#484941")
    fig.savefig(output,dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("summary",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    figure(a.summary,a.output)
