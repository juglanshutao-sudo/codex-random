"""Render the canonical CSVs without rerunning the simulation."""
import argparse
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def render(folder):
    with (folder/"risk.csv").open() as file:
        records = list(csv.DictReader(file))
    colors = {"plugin":"#384758","scaled":"#217367","jackknife":"#ae5036"}
    labels = {"plugin":"Empirical","scaled":"n/(n−1)","jackknife":"Jackknife"}
    law_names = {"LN05":"Lognormal  ·  σ = 0.5","LN12":"Lognormal  ·  σ = 1.2",
                 "P30":"Pareto I  ·  α = 3","P125":"Pareto I  ·  α = 1.25",
                 "Z50":"Zero mass  ·  p = 0.50","Z85":"Zero mass  ·  p = 0.85"}
    with plt.rc_context({"font.family":"DejaVu Sans","axes.spines.top":False,
                         "axes.spines.right":False,"axes.spines.left":False,
                         "axes.labelcolor":"#34454d","xtick.color":"#34454d",
                         "ytick.color":"#34454d","axes.titlecolor":"#26363d","svg.fonttype":"none"}):
        fig, axs = plt.subplots(2,3, figsize=(11.2,6.7),sharex=True,sharey=True)
        fig.subplots_adjust(left=.09,right=.98,top=.76,bottom=.16,wspace=.17,hspace=.36)
        fig.text(.08,.94,"Bias and sample size",fontsize=23,weight="bold",color="#24353c")
        fig.text(.08,.875,"Mean estimate minus population Gini   •   equal y-axis across panels",size=11,color="#475a63")
        legend = [Line2D([0],[0],marker="o",color=c,label=labels[m],lw=2,ms=5) for m,c in colors.items()]
        fig.legend(handles=legend,loc="upper right",bbox_to_anchor=(.99,.96),ncol=3,frameon=False)
        for ax,(law,name) in zip(axs.flat,law_names.items()):
            ax.set_title(name,loc="left",fontsize=12,weight="bold")
            ax.grid(axis="y",color="#dae0e1",linewidth=.7)
            ax.axhline(0,color="#697a81",lw=1)
            for m,c in colors.items():
                rows = sorted((r for r in records if r["group"]=="primary" and r["law"]==law and r["method"]==m),key=lambda r:int(r["n"]))
                ax.errorbar(range(3),[float(r["bias"]) for r in rows],
                            yerr=[1.96*float(r["bias_mcse"]) for r in rows],color=c,
                            fmt="o-",lw=1.9,ms=4.5,capsize=2)
            ax.set_xticks([0,1,2],["8","32","128"])
            ax.set_xlim(-.15,2.15)
            ax.tick_params(length=0,pad=4)
            ax.spines["bottom"].set_color("#abb8bf")
        for ax in axs[-1,:]:
            ax.set_xlabel("Sample size")
        for ax in axs[:,0]:
            ax.set_ylabel("Bias")
        fig.text(.08,.055,"Error bars show 95% Monte Carlo uncertainty. Zero-mass panels condition on at least two positive observations.",fontsize=9,color="#475a63")
        fig.savefig(folder/"bias-atlas.png",dpi=160)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=Path("evidence/canonical"))
    render(parser.parse_args().folder)
