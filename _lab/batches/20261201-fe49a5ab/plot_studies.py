"""Render four panels from this batch's checked-in experiment results (Matplotlib)."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLUE, ORANGE, GREEN = "#1b637a", "#b44925", "#307757"

def table(project, path, delimiter=","):
    with (ROOT / project / path).open() as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))

def floating(ax):
    subject = ROOT / "sumledger--fe49a5ab--p01"
    data = json.loads((subject / "evidence/summary.json").read_text())
    subset = {r["method"]: r["correct"] for r in data["groups"]
              if r["case"] == "sandwich" and r["scale"] == 0}
    keys = ["sequential", "pairwise", "kahan", "neumaier", "fsum"]
    heights = [subset[k] for k in keys]
    bars = ax.bar(range(len(keys)), heights, color=[BLUE,BLUE,BLUE,GREEN,GREEN])
    ax.bar_label(bars, padding=3)
    ax.set(xticks=range(len(keys)), xticklabels=["Sequential","Pairwise","Kahan","Neumaier","fsum"],
           ylabel="Correctly rounded sums / 36 orders", ylim=(0,41))
    ax.set_title("SumLedger   |   Cancellation sandwich", loc="left")

def calibration(ax):
    rows = table("calibridge--fe49a5ab--p02", "evidence/main/contrasts.csv")
    scenes = ["stable", "tail_shift", "concept_shift", "folded", "calibrated"]
    for n, color, shift in [(32, ORANGE, -.10), (1024, BLUE, .10)]:
        lookup = {r["scenario"]: float(r["delta"]) for r in rows if
                  r["method"]=="pav" and r["baseline"]=="identity" and r["metric"]=="regret" and int(r["n_fit"])==n}
        ax.scatter([i+shift for i in range(5)], [lookup[s] for s in scenes],
                   color=color, label=f"{n} training labels", s=45, zorder=3)
    ax.axhline(0,color="#444444",lw=.8)
    ax.set(xticks=range(5),xticklabels=["Stable","Tail shift","Concept\nshift","Folded","Calibrated"],
           ylabel="Mean Brier regret difference")
    ax.legend(loc="lower left",frameon=False, fontsize=8)
    ax.set_title("Calibridge   |   PAV minus original score",loc="left")

def fill(ax):
    rows = table("fillfront--fe49a5ab--p03","evidence/study.tsv","\t")
    for method,color,marker in [("natural",ORANGE,"s"),("static",BLUE,"o"),("dynamic",GREEN,"^")]:
        pairs=sorted((int(r["size"]),int(r["peak"])) for r in rows
                     if r["family"]=="tree" and r["labels"]=="canonical" and r["method"]==method)
        x,y=zip(*pairs)
        ax.plot(x,y,marker=marker,color=color,label=method.capitalize())
    ax.set(xlabel="Height of breadth-first-labelled perfect tree",ylabel="Peak scalar front (vertices)",
           yscale="log",yticks=[2,4,8,16,32,64,128])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda val,pos: f"{val:g}"))
    ax.legend(frameon=False,fontsize=8)
    ax.set_title("Fillfront   |   Elimination order",loc="left")

def timing(ax):
    rows=table("tickcarry--fe49a5ab--p04","evidence/study.csv")
    keys=["whole","aligned","edits","ones"]
    for shift,policy,color,marker in [(-.14,"frame_round",ORANGE,"s"),(0,"packet_reset",BLUE,"o"),(.14,"carry",GREEN,"^")]:
        values={r["case"]:int(r["end_error"]) for r in rows if r["rate"]=="48000" and
                r["clock"]=="continuous" and r["policy"]==policy}
        ax.scatter([i+shift for i in range(4)],[values["ntsc30-"+k] for k in keys],color=color,marker=marker,
                label=policy.replace("_"," ").capitalize())
    ax.axhline(0,color="#444444",lw=.6,zorder=0)
    ax.set(xticks=range(4),xticklabels=["Whole","Aligned","Edited","1-frame"],ylabel="Signed end error (audio samples)",
           xlabel="Packet layout at 48 kHz and 30000/1001 fps")
    ax.legend(frameon=False,fontsize=8)
    ax.set_title("Tickcarry   |   Resetting time at a cut",loc="left")

def main():
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.titleweight":"bold","axes.titlesize":12,"axes.titlepad":12,
                         "savefig.facecolor":"white","axes.axisbelow":True})
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for draw,axis in zip((floating,calibration,fill,timing),axes.flat):
        draw(axis)
        axis.grid(axis="y",color="#dce3e4",linewidth=.7)
    fig.savefig(HERE/"research.png",dpi=148)
if __name__=="__main__":
    main()
