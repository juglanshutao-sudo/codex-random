"""Render the per-well accuracy comparison in crosscheck.json (matplotlib only)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


def main():
    directory = Path(__file__).parent
    data = json.loads((directory / "crosscheck.json").read_text())
    folds = data["folds"]
    fig, ax = plt.subplots(figsize=(8.6, 5.9))
    fig.subplots_adjust(left=.22, right=.88, top=.78, bottom=.14)
    fig.patch.set_facecolor("white")
    background, ink, accent, neutral = "#e2e7e6", "#19342d", "#007f69", "#586875"
    fig.text(.055,.94,"Predicting lithology in an unseen well", color=ink,
             fontsize=20, weight="bold", va="top")
    fig.text(.055,.877,"FORCE 2020  /  10 held-out wells  /  6,305 interpreted depth samples",
             color=neutral, fontsize=10)
    for idx, fold in enumerate(folds):
        b, m = fold["majority"]["accuracy"], fold["pruned"]["accuracy"]
        ax.plot([b,m],[idx,idx],color="#b0c9c1",linewidth=2.7, zorder=1)
        ax.scatter(b,idx,s=40,facecolors="white",edgecolors=neutral,linewidth=1.6,zorder=2)
        ax.scatter(m,idx,s=46,color=accent,linewidth=0,zorder=3)
        ax.text(1.11,idx, f"{fold['pruned']['samples']:,}", fontsize=9, ha="right",
                color=neutral, va="center", transform=ax.get_yaxis_transform())
    ax.text(1.11,1.045,"Samples",ha="right",fontsize=9,color=neutral,transform=ax.transAxes)
    ax.set_yticks(range(len(folds)),[f["test_well"] for f in folds])
    ax.set_ylim(len(folds)-.55,-.55)
    ax.set_xlim(0,1)
    ax.set_xticks([i/5 for i in range(6)])
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.set_xlabel("Held-out accuracy",labelpad=6,color=ink)
    ax.grid(axis="x",color=background,zorder=0)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, colors=ink, labelsize=9, pad=5)
    handles = [Line2D([],[],linestyle="",marker="o",markeredgewidth=1.4,markeredgecolor=neutral,
                      markerfacecolor="white",label="Training majority"),
               Line2D([],[],linestyle="",marker="o",markeredgecolor=accent,markerfacecolor=accent,
                      label="Validation-pruned tree")]
    fig.legend(handles=handles,loc="upper left",bbox_to_anchor=(.047,.85),ncol=2,
               frameon=False,fontsize=9,handlelength=1.0,handletextpad=.5)
    fig.text(.055,.035,"Each fold grew the tree on seven wells and pruned it on two. Data from Bormann et al. (2020), Zenodo 4351156.",
             color=neutral,fontsize=8)
    fig.savefig(directory/"well-accuracy.png",dpi=160,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    main()
