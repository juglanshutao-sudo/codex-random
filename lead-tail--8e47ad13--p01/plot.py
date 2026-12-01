"""Render the registered example from the CSV files. Optional matplotlib dependency."""
import csv
import sys
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def rows(folder, name):
    with (folder / name).open() as handle:
        return list(csv.DictReader(handle))


def plot(folder, output):
    curves = rows(folder, "curves.csv")
    policy = rows(folder, "policy.csv")
    main = [r for r in policy if Fraction(r["target"]) == Fraction(95, 100)]
    if len(main) != 2 or main[0]["normal_r"] != main[1]["normal_r"]:
        raise ValueError("figure expects two curves and a shared 95% normal reorder point")
    rstar = int(main[0]["normal_r"])
    fig, (ax, detail) = plt.subplots(2, 1, figsize=(8.5, 6.4), gridspec_kw={"height_ratios":[3.5,1]})
    fig.subplots_adjust(left=0.115, right=0.94, bottom=0.11, top=0.85, hspace=0.84)
    fig.suptitle("The same reorder point, two service levels", x=0.115, y=0.966,
                 ha="left", size=18, weight="bold")
    fig.text(0.115,0.904,"Independent replenishment windows · exact discrete distributions",size=10,color="#394d59")
    colors = ["#166c70", "#974021"]
    for row, color, marker in zip(main, colors, ["o","s"]):
        name = row["law"]
        values = [d for d in curves if d["law"] == name]
        xx = [int(d["units"]) for d in values]
        yy = [float(Fraction(d["service"])) for d in values]
        ax.step(xx+[max(int(d["units"]) for d in curves)],yy+[yy[-1]],where="post",color=color,lw=2,label=f"Supplier {name}")
        score = float(Fraction(row["service_normal"]))
        ax.scatter(rstar,score,color=color,marker=marker,zorder=3)
        y = 1 if row is main[0] else 0
        detail.scatter(int(row["exact_r"]),y,c=color,marker=marker,s=65,zorder=3)
        position = int(row["exact_r"])
        left = position < rstar
        detail.annotate(f"{position} units", (position,y), xytext=(-10 if left else 10,-4),
                        ha="right" if left else "left", textcoords="offset points", color=color)
    ax.axvline(rstar,ls=":",color="#4d5960")
    ax.axhline(.95,ls="--",color="#788388",lw=1)
    ax.text(.015,.95," 95% target",transform=ax.get_yaxis_transform(),va="top",color="#485458",size=9)
    ax.set(xlabel="Starting stock (units)",ylabel="Cycle service probability",ylim=(-.03,1.07))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="lower right",frameon=False)
    detail.set(title="Minimum stock to reach 95% service",xlabel="Starting stock (units)",ylim=(-.6,1.6))
    detail.set_yticks([1,0], [r["law"] for r in main])
    detail.set_xlim(ax.get_xlim())
    detail.axvline(rstar,ls=":",color="#4d5960")
    detail.text(rstar,1.45,f"normal: {rstar}",ha="center",size=9,color="#485458")
    for panel in (ax,detail):
        panel.spines[["top","right"]].set_visible(False)
        panel.grid(axis="y",alpha=.16)
    fig.savefig(output,dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]),Path(sys.argv[2]))
