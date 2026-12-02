"""Optional research figure. Reads the primary demo and exports the plotted data."""
import csv
import os
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory

from model import finite


def draw():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    base = Path(__file__).parent / "demo" / "principal"
    series = []
    for i in range(101):
        rho = F(i,100)
        curves, limit = finite((6,3,1),rho,(0,1,2),60,True)
        finite_gap = sum(a-b for a,b in zip(curves["mtf"],curves["transpose"]))/60
        series.append((float(rho),float(finite_gap),float(limit["mtf"]-limit["transpose"])))
    with (base/"figure-data.csv").open("w",newline="") as raw:
        w = csv.writer(raw)
        w.writerow(["rho","finite_gap","stationary_gap"])
        w.writerows(series)
    with (base/"summary.csv").open() as f:
        sims = list(csv.DictReader(f))
    fig, ax = plt.subplots(figsize=(8,4.6),layout="constrained")
    x,y,z = zip(*series)
    ax.axhline(0,color="#515b60",linewidth=.8)
    ax.plot(x,y,color="#126557",linewidth=2.2,label="Finite horizon (60 requests)")
    ax.plot(x,z,color="#4f668e",linewidth=1.6,linestyle="--",label="Stationary")
    ax.errorbar([float(F(row["rho"])) for row in sims],[float(row["sample_gap"]) for row in sims],
                yerr=[1.96*float(row["paired_se"]) for row in sims],fmt="o",markersize=4,capsize=3,
                color="#a1442a",label="Paired simulation (approx. 95% CI)")
    ax.set(xlabel="Persistence probability",ylabel="MTF − transpose (comparisons / request)",
           title="The cheaper search rule changes near 20% persistence")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False,loc="upper right")
    ax.spines[["top","right"]].set_visible(False)
    fig.savefig(base/"cost-gap.png",dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as directory:
        os.environ["MPLCONFIGDIR"] = directory
        draw()
