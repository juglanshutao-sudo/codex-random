"""Render the published figure from exported data. Requires matplotlib."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


def render(data, output):
    with (data / "directions.csv").open() as stream:
        profile = list(csv.DictReader(stream))
    sizes = [s["width"] for s in json.loads((data / "scenes.json").read_text())]
    n = max(sizes)
    pixels = [[0]*n for _ in range(n)]
    unstable = {"switch": ([], []), "added-tie": ([], [])}
    sources = []
    with gzip.open(data / "pixels.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            if row["mask"] != "5-7-11" or row["geometry"] != "triad" or int(row["width"]) != n:
                continue
            x, y = int(row["x"]), int(row["y"])
            pixels[y][x] = int(row["certified"] == "0")
            kind = row["relation"]
            if kind in unstable:
                unstable[kind][0].append(x)
                unstable[kind][1].append(y)
            if row["euclid_sq"] == "0":
                sources.append((x, y))
    fig, (curve, field) = plt.subplots(1, 2, figsize=(11.8, 5.3),
                                       gridspec_kw={"width_ratios":[1.22, 1]})
    fig.subplots_adjust(left=.075, right=.975, bottom=.235, top=.79, wspace=.28)
    fig.text(.075,.935,"How a grid changes the nearest point",size=22,weight="bold")
    fig.text(.075,.873,"Unit-square pixels  /  Axial weight held fixed",size=11,color="#4b5563")
    colors = {"3-4":"#594199", "5-7":"#a25209", "5-7-11":"#00695d"}
    for name, color in colors.items():
        curve.plot([float(r["degrees"]) for r in profile],
                   [100*float(r[name]) for r in profile], color=color,
                   linewidth=2.5, label=name, linestyle="--" if name=="5-7" else "-")
    curve.axhline(0,color="#444",linewidth=.8)
    curve.grid(axis="y",alpha=.23)
    curve.set(xlim=(0,45), ylim=(-6.5,8.7), xticks=(0,10,20,30,40,45),
              xlabel="Angle from horizontal (degrees)",ylabel="Signed distance error (%)")
    curve.set_title("A   Error by direction", loc="left",weight="bold",pad=12)
    curve.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.22),frameon=False)
    curve.spines[["top","right"]].set_visible(False)
    field.imshow(pixels,origin="upper",interpolation="nearest",vmin=0,vmax=1,
                 cmap=ListedColormap(["#e9eff0","#e4c786"]))
    for kind,color,marker in (("switch","#a22937","o"),("added-tie","#243a75","x")):
        field.scatter(*unstable[kind],c=color,s=11,marker=marker,linewidths=.7)
    field.scatter(*zip(*sources),c="#172c32",marker="*",s=80,linewidths=.4)
    field.set_title(f"B   Nearest-source test  /  {n} × {n}",loc="left",weight="bold",pad=12)
    field.set(xlabel="Pixel x",ylabel="Pixel y")
    for spine in field.spines.values():
        spine.set_visible(False)
    keys = [Patch(facecolor="#e4c786",label="Uncertified"),
            Line2D([],[],color="#a22937",marker="o",ls="",label="Switch"),
            Line2D([],[],color="#243a75",marker="x",ls="",label="Added tie"),
            Line2D([],[],color="#172c32",marker="*",ls="",label="Source")]
    field.legend(handles=keys,ncol=2,loc="upper center",bbox_to_anchor=(.5,-.19),frameon=False,
                 handlelength=1.2,columnspacing=1.35)
    fig.savefig(output,dpi=160,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    render(args.data,args.output)
