"""Publication figures. Loaded only when exporting artwork."""
from pathlib import Path
from textwrap import shorten

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib import font_manager

BG = "#f8f5ee"
INK = "#24362e"
GREEN = "#246557"
RUST = "#aa471c"
GRID = "#d6d2c7"


def setup():
    available = {x.name for x in font_manager.fontManager.ttflist}
    plt.rcParams.update({"font.family": ["DejaVu Sans"] + [
        x for x in ["Noto Sans CJK JP", "Noto Sans CJK SC"] if x in available
    ], "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
        "ytick.color": INK, "svg.fonttype": "none", "axes.unicode_minus": False})


def label(value, limit=22):
    return value if len(value) <= limit else value[:limit-1] + "…"


def matrix_plot(matrix, order, best, classes, directory, anchored=False):
    setup()
    n = len(order)
    for start in range(0, len(matrix.types), 16):
        columns = matrix.types[start:start + 16]
        w = len(columns)
        width = max(9, 0.62 * w + 5.5)
        fig, axes = plt.subplots(1, 2, figsize=(width, 3.2 + n * .38), facecolor=BG)
        fig.subplots_adjust(left=.105, right=.98, top=.72, bottom=.19, wspace=.48)
        fig.text(.045,.91, "Presence across assemblages", fontsize=22, weight="bold")
        fig.text(.046,.84, f"{n} assemblages  /  {len(matrix.types)} types  /  "
                 f"{best} minimum gaps  /  {classes:,} optimal reversal classes", fontsize=11)
        for ax, names, heading in zip(axes, [tuple(matrix.rows), order], ["As recorded", "Minimum-gap order"]):
            ax.set_title(heading, loc="left", fontsize=12, weight="bold", pad=8)
            ax.set_xlim(-.5, w-.5)
            ax.set_ylim(n-.5,-.5)
            ax.set_facecolor(BG)
            ax.set_xticks(range(w), [label(k, 16) for k in columns], fontsize=9,
                          rotation=35 if max(map(len, columns)) > 4 else 0, ha="right" if max(map(len, columns)) > 4 else "center")
            ax.set_yticks(range(n), [label(k) for k in names], fontsize=9)
            ax.tick_params(length=0)
            for sp in ax.spines.values():
                sp.set_visible(False)
            for col in range(w):
                occupied = [i for i,x in enumerate(names) if matrix.rows[x] >> (col + start) & 1]
                for i in range(n):
                    present = i in occupied
                    ax.add_patch(Rectangle((col-.45,i-.42), .9,.84, facecolor=GREEN if present else BG,
                                           edgecolor=GREEN if present else GRID, linewidth=.8))
                    if occupied and occupied[0] < i < occupied[-1] and not present:
                        ax.plot(col,i,marker="x",color=RUST,ms=7,mew=1.5)
        handles = [Rectangle((0,0),1,1,fc=GREEN), Rectangle((0,0),1,1,fc=BG,ec=GRID),
                   Line2D([0],[0],color=RUST,marker="x",linestyle="none")]
        fig.legend(handles, ["Recorded", "Absent", "Internal gap"], loc="lower left",
                   bbox_to_anchor=(.04,.015), ncol=3, frameon=False, fontsize=9)
        fig.text(.97,.05,"Anchor-oriented" if anchored else "Direction undetermined",ha="right",fontsize=9,color=INK)
        suffix = "" if len(matrix.types)<=16 else f"-{start+1:03d}"
        fig.savefig(directory / f"matrix{suffix}.png", dpi=145)
        plt.close(fig)


def study_plot(rows, directory):
    setup()
    fig, axes = plt.subplots(1, 2, figsize=(10,4.5), facecolor=BG, sharex=True)
    fig.subplots_adjust(left=.17,right=.96,top=.72,bottom=.17,wspace=.3)
    fig.text(.05,.91,"How often does each method recover more pairs?",fontsize=19,weight="bold")
    fig.text(.05,.83,"Each bar contains the same 40 seeds. Lower folded Kendall distance wins.",fontsize=11)
    colors = [GREEN, "#d3cbb9", RUST]
    for ax,width in zip(axes, ("short","long")):
        selected = [r for r in rows if r["width"]==width]
        for y,r in enumerate(selected):
            prev = 0
            for field,color in zip(["exact_wins","ties","greedy_wins"],colors):
                val=r[field]
                ax.barh(y,val,left=prev,height=.6,color=color)
                if val>=3:
                    ax.text(prev+val/2,y,str(val),ha="center",va="center",fontsize=9,
                            color=INK if field=="ties" else "white")
                prev += val
        ax.set_title(f"{width.capitalize()} type spans",fontsize=12,loc="left",weight="bold")
        ax.set_facecolor(BG)
        ax.set_yticks(range(4),["Complete","Missed only","False only","Both"] if width=="short" else [""]*4)
        ax.invert_yaxis()
        ax.set_xticks([0,10,20,30,40])
        ax.set_xlim(0,40)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.legend([Rectangle((0,0),1,1,fc=c) for c in colors],
               ["Minimum gap wins","Tied","Jaccard wins"],loc="lower center",ncol=3,frameon=False)
    fig.savefig(directory / "comparison.png",dpi=150)
    plt.close(fig)
