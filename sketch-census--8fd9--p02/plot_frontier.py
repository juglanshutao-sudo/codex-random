"""Optional publication figure: python plot_frontier.py groups.csv output.png"""
import argparse
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("groups")
    cli.add_argument("output")
    args = cli.parse_args()
    with open(args.groups, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    fig, axs = plt.subplots(1, 2, figsize=(10.4,4), layout="constrained")
    colors = {"raw":"#55595d", "small":"#8c521e", "ertl":"#006d77"}
    low = [r for r in rows if int(r["width"]) == 64 and 64 <= int(r["n"]) <= 256]
    ax = axs[0]
    for method, label, marker in (("raw","Raw HLL","o"),("small","Small-range correction","s"),
                                  ("ertl","Ertl two-end correction","D")):
        ax.plot([int(r["n"]) for r in low], [float(r[f"{method}_all_rrmse"]) for r in low],
                marker=marker, color=colors[method], label=label)
    ax.set(title="Error at the small-range switch", xlabel="Distinct input keys · 64-bit hash",
           ylabel="Relative RMSE across all 64 seeds", ylim=(0,0.35))
    ax.set_xticks([64,96,128,160,192,256])
    ax.legend(frameon=False, fontsize=8)
    ax = axs[1]
    for w, color, marker in ((10,"#a13c36","o"),(12,"#156774","s"),(16,"#363a49","D")):
        grp = [r for r in rows if int(r["width"]) == w and int(r["n"]) >= 1024]
        xs = [int(r["n"]) for r in grp]
        ys = [float(r["finite_fraction"]) for r in grp]
        ax.plot(xs,ys,color=color,marker=marker,label=f"{w}-bit hash")
        if w == 10:
            point = xs.index(8192)
            ax.annotate("2 of 64",xy=(8192,ys[point]),xytext=(5,11),
                        textcoords="offset points", color=color, fontsize=8)
    ax.set_xscale("log",base=2)
    ax.set_xticks([1024,2048,4096,8192,16384,32768],["1k","2k","4k","8k","16k","32k"])
    ax.set(title="When the register state saturates", xlabel="Distinct input keys · k = 1024",
           ylabel="Seeds with finite Ertl estimate", ylim=(-0.06,1.10))
    ax.legend(frameon=False, fontsize=8, loc="center left")
    for ax in axs:
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", color="#d8d9d5", linewidth=0.7)
        ax.set_axisbelow(True)
    fig.savefig(args.output,dpi=155,metadata={"Software":"Sketch Census / Matplotlib"})


if __name__ == "__main__":
    main()
