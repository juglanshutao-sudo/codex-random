"""Plot the post-review null experiment. Requires matplotlib."""
import argparse
from fractions import Fraction as F
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from mcnemar import mixture


def plot(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = [mixture(16, F(1,20), F(i,100), F(1,2)) for i in range(101)]
    fig, ax = plt.subplots(figsize=(8.4,4.4), layout="constrained")
    for key, label, color, style in [("exact","Exact rule","#0c5875","-"),
                                      ("mid","Mid-p rule","#b13c21","--")]:
        ax.plot([float(F(r["rho"])) for r in rows], [r[key]["mixture_rate"] for r in rows],
                style, color=color, linewidth=2, label=label)
        for i in (50,95,100):
            ax.plot(i/100, rows[i][key]["mixture_rate"], "o", color=color, markersize=4)
    ax.axhline(.05, color="#3b3b3b", linewidth=1.1, linestyle=":", label="Nominal 5%")
    ax.set(title="Rejection probability when the number of discordant pairs varies",
           xlabel="Probability that one pair changes (ρ)", ylabel="Null rejection probability",
           xlim=(-.01,1.01), ylim=(0,.085))
    ax.text(.02,.94,"16 independent pairs · equally likely directions",transform=ax.transAxes,
            ha="left",va="top",color="#303030")
    ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.grid(axis="y",alpha=.15)
    ax.legend(loc="upper left",bbox_to_anchor=(0,.90),frameon=False)
    fig.savefig(out,dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("demo/mixture.png"))
    plot(p.parse_args().out)
