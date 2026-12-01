"""Build the shipped English technical plate from the performed score (SVG)."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def fill_path(vessel, rows, duration):
    """Piecewise exponential drainage and instantaneous jumps, to 0.02% full scale."""
    x, y = [0.0], [vessel["initial"]]
    k = vessel["leak_per_s"]
    tolerance = 0.0002

    def drain(start, initial, end):
        # Linear interpolation error is bounded by max |f''| * interval² / 8.
        # For exponential decay the left endpoint bounds |f''| throughout.
        span = end - start
        if span <= 0:
            return
        if initial > tolerance and initial * (k*span)**2 / 8 > tolerance:
            mid = start + span / 2
            drain(start, initial, mid)
            drain(mid, initial * np.exp(-k*(mid-start)), end)
        else:
            x.append(end)
            y.append(initial * np.exp(-k*span))

    for row in rows:
        time = float(row["time_s"])
        drain(x[-1], y[-1], time)
        x.append(time)
        y.append(float(row["fill_after"]))
    drain(x[-1], y[-1], duration)
    return x, y


def draw(folder):
    def read(name):
        with (folder/name).open(encoding="utf-8") as file:
            return list(csv.DictReader(file))
    events = read("events.csv")
    spans = read("weather.csv")
    scene = json.loads((folder/"performance.json").read_text())
    duration = scene["duration_s"]
    colors = ["#147b79", "#965003", "#8f4a5c", "#547846", "#633f78", "#46759e", "#656d27", "#653c21"]
    paper, ink = "#f7f2e7", "#2d3838"
    with plt.rc_context({"svg.fonttype":"none","svg.hashsalt":"rain-vessels","font.family":"DejaVu Sans",
                         "font.size":10, "axes.facecolor":paper,"figure.facecolor":paper,
                         "text.color":ink,"axes.labelcolor":ink,"xtick.color":ink,"ytick.color":ink}):
        fig, axes = plt.subplots(3, sharex=True, figsize=(11.4,6.3),
                                 gridspec_kw={"height_ratios":[0.8,1.55,1.9]})
        fig.subplots_adjust(left=0.12,right=0.97,top=0.76,bottom=0.12,hspace=0.40)
        fig.text(0.12,0.925,"Rain Vessels",fontsize=30,fontweight="bold")
        fig.text(0.12,0.863,f"Performance score  /  {duration:g} s  /  {len(events)} drops  /  seed {scene['seed']}",
                 fontsize=12)
        ax = axes[0]
        for span in spans:
            x, end, rate = (float(span[k]) for k in ("start","end","arrivals_per_s"))
            ax.fill_between([x,end], [rate,rate], color=ink if span["state"]=="sheet" else "#94adaa", lw=0)
        ax.set_ylabel("Arrival rate\n(drops/s)", rotation=0,ha="right",va="center",labelpad=13)
        ax.set_ylim(0,max([1]+[float(x["arrivals_per_s"]) for x in spans])*1.05)
        for i,v in enumerate(scene["vessels"]):
            rows = [e for e in events if e["vessel"] == v["id"]]
            color = colors[i]
            for mode,marker in [("wall","|"),("water","o")]:
                hits = [float(e["time_s"]) for e in rows if e["contact"] == mode]
                axes[1].scatter(hits,[i]*len(hits),s=82 if mode=="wall" else 15,
                                marker=marker,color=color,linewidths=1.3 if mode=="wall" else 0, alpha=0.85)
            x, y = fill_path(v, rows, duration)
            axes[2].plot(x,np.array(y)*100,color=color,lw=1.5,label=v["id"])
        axes[1].set_ylim(-0.5,len(scene["vessels"])-0.5)
        axes[1].set_yticks(range(len(scene["vessels"])),[v["id"] for v in scene["vessels"]])
        axes[1].set_title("Wall |      Water ●",loc="right",fontsize=9)
        axes[2].set_ylabel("Fill (%)",rotation=0,ha="right",va="center")
        axes[2].set_yticks([0,50,100]); axes[2].set_ylim(0,105)
        axes[2].legend(loc="lower right",frameon=True,facecolor=paper,edgecolor="none",ncol=3,fontsize=8)
        axes[2].set_xlabel("Elapsed seconds",loc="right")
        for ax in axes:
            for s in scene["sections"][:-1]:
                ax.axvline(s["end"],color="#a29c8d",linewidth=0.67,zorder=0,ls="--")
            ax.spines[["top","left","right"]].set_visible(False)
            ax.spines["bottom"].set_color("#a29c8d")
            ax.tick_params(axis="both",length=3)
            ax.set_xlim(0,duration)
        fig.savefig(folder/"score.svg",metadata={"Date":None,"Title":"Rain Vessels / Performance score"})
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path,default=Path(__file__).resolve().parent/"edition")
    draw(parser.parse_args().folder)
