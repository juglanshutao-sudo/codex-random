"""Make a single static, exportable composite from the same raw data and images."""
import csv
import os
import tempfile

import numpy as np

from fixtures import horizon, PALETTES
from mosaic import reconstruct, decode


def draw(out):
    with tempfile.TemporaryDirectory(dir=out) as cache:
        os.environ.setdefault("MPLCONFIGDIR",cache)
        os.environ.setdefault("XDG_CACHE_HOME",cache)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        create_figure(out,plt)


def create_figure(out,plt):
    with (out/"scale_probe.csv").open() as f:
        sweep = list(csv.DictReader(f))
    code_color,light_color = "#934d32","#176c71"
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,
                         "axes.spines.right":False,"axes.labelcolor":"#273741",
                         "text.color":"#273741","axes.titlecolor":"#203643"})
    fig = plt.figure(figsize=(12,7.9),layout="constrained",facecolor="white")
    fig.suptitle("Tile light  /  Color error depends on what a tile represents",
                 fontsize=19,fontweight="bold")
    panel = fig.add_gridspec(2, 1, height_ratios=[.9,1],hspace=.07)
    top = panel[0].subgridspec(1,3,wspace=.04)
    bottom = panel[1].subgridspec(1,2,wspace=.12)
    source = horizon()/255
    palette = PALETTES["studio12"]/255
    for index,(caption,image) in enumerate([
        ("Source  /  93 × 65",source),
        ("sRGB average + match",reconstruct(source,4,"code","code",palette)),
        ("Linear average + match",reconstruct(source,4,"linear","linear",palette)),
    ]):
        ax = fig.add_subplot(top[index])
        ax.imshow(image,interpolation="nearest",vmin=0,vmax=1)
        ax.set_title(caption,fontsize=13,loc="left",pad=8)
        ax.set_axis_off()

    ax = fig.add_subplot(bottom[0])
    for name,color in [("code",code_color),("linear",light_color)]:
        filtered = [r for r in sweep if r["fixture"]=="neutral" and r["cell"]=="1" and r["method"]==name]
        ax.plot([float(r["sigma"]) for r in filtered], [float(r["de76_rms"]) for r in filtered],
                color=color,marker="o",markersize=4,label="sRGB" if name=="code" else "Linear light")
    ax.set_title("Checkerboard  /  blur changes the ranking",loc="left")
    ax.set_xlabel("Gaussian blur σ (source pixels)")
    ax.set_ylabel("RMS ΔE76 after blur")
    ax.set_xticks([0,1,2,3,4])
    ax.grid(axis="y",alpha=.2)
    ax.legend(frameon=False)

    ax = fig.add_subplot(bottom[1])
    source = np.zeros((8,32,3))
    source[:,12:] = 1
    for method,color,dash in [("source","#435361",":"),("code",code_color,"-"),("linear",light_color,"--")]:
        image = source if method=="source" else reconstruct(source,8,method,"free",None)
        label = {"source":"Original","code":"sRGB","linear":"Linear light"}[method]
        ax.stairs(decode(image[0,:,0]),np.arange(33),label=label,color=color,linestyle=dash,
                  linewidth=2,baseline=None)
    ax.set_xlim(3,25)
    ax.set_ylim(-.08,1.08)
    ax.set_xticks([4,8,12,16,20,24])
    ax.set_yticks([0,.25,.5,.75,1])
    ax.grid(axis="y",alpha=.2)
    ax.set_title("Off-grid edge  /  the step moves to tile seams",loc="left")
    ax.set_xlabel("Source pixel coordinate")
    ax.set_ylabel("Relative display luminance")
    ax.legend(frameon=False)
    fig.savefig(out/"tile-light.png",dpi=150)
    plt.close(fig)
