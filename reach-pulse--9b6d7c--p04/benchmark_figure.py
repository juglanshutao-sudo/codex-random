"""Render the HEC-1 comparison from benchmark output. Matplotlib is optional."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(path, destination):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    selected = [r for r in rows if int(r["subreaches"]) == 2]
    if not selected:
        raise ValueError("图表需要包含两个子河段的比较结果")
    time = [float(r["time_h"]) for r in selected]
    with plt.rc_context({"font.size":10, "font.family":"DejaVu Sans"}):
        fig, (hydro, residual) = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True,
                                             gridspec_kw={"height_ratios":[2,1]})
        fig.subplots_adjust(left=.12, right=.96, top=.83, bottom=.13, hspace=.18)
        fig.text(.12,.95,"Replaying the HEC-1 calibration event", fontsize=17, weight="bold")
        fig.text(.12,.89,"Table 12.5   /   16 samples   /   12-hour spacing", color="#405666")
        def values(name):
            return [float(r[name]) for r in selected]
        hydro.plot(time, values("inflow_cfs"), "--", lw=1.3, c="#89959b", label="Inflow")
        hydro.plot(time, values("with_local_cfs"), c="#14736b", lw=2.3, label="Two subreaches")
        hydro.scatter(time, values("observed_cfs"), facecolors="white", edgecolors="#26384d",
                      s=29, linewidths=1.4, label="Observed outlet", zorder=4)
        hydro.set_ylabel("Discharge (cfs)")
        hydro.legend(loc="upper right", frameon=False)
        residual.axhline(0,c="#86959d",lw=.8)
        for count, color in ((1,"#b15b2b"),(2,"#14736b"),(3,"#535185")):
            points = [r for r in rows if int(r["subreaches"]) == count]
            if points:
                residual.plot(time, [float(r["diff_observed_cfs"]) for r in points],
                              c=color, marker=".", markersize=4, lw=1.3,
                              label=f"{count} subreach"+("es" if count!=1 else ""))
        residual.set_ylabel("Model − observed\n(cfs)")
        residual.set_xlabel("Hours from first observation")
        residual.set_xticks(range(0,181,24))
        residual.legend(loc="lower right", frameon=False, ncol=3, fontsize=8)
        for ax in (hydro,residual):
            ax.spines[["top","right"]].set_visible(False)
            ax.grid(axis="y",lw=.55,alpha=.28)
        fig.savefig(destination,dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("traces", type=Path)
    p.add_argument("image", type=Path)
    args = p.parse_args()
    draw(args.traces, args.image)
