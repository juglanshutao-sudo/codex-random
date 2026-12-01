"""Rebuild the published sample figure from the study tables."""
import argparse
import csv
import gzip
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(study_path, target):
    with gzip.open(study_path/"samples.csv.gz", "rt") as source:
        rows = [r for r in csv.DictReader(source) if r["length"] == "32" and r["order"] == "4"
                and float(r["phase"]) == 0 and float(r["cutoff"]) == 0.06
                and r["history"] in ("upper", "lower")]
    expected = list(range(32))
    rows.sort(key=lambda row: (row["history"], int(row["index"])))
    for kind in ("upper", "lower"):
        group = [r for r in rows if r["history"] == kind]
        if [int(r["index"]) for r in group] != expected:
            raise ValueError(f"figure requires 32 unique, indexed samples for {kind} history")
        if any(not np.isfinite(float(r[field])) for r in group
               for field in ("reference", "observed", "gust")):
            raise ValueError("figure input contains a non-finite amplitude")

    def values(kind, field):
        return np.array([float(r[field]) for r in rows if r["history"] == kind])

    for field in ("observed", "gust"):
        if not np.array_equal(values("upper", field), values("lower", field)):
            raise ValueError("twins must have the same observed crop and crop-only estimate")

    t = values("upper", "index")
    hi, lo = values("upper","reference"), values("lower","reference")
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(8.2, 5.8), sharex=True, layout="constrained",
                                 gridspec_kw={"height_ratios": [2,1]})
    fig.suptitle("The same crop has two long-context answers", fontsize=17, fontweight="bold")
    ax.plot(t,values("upper","observed"),".",color="#737373",label="Observed crop",ms=4)
    ax.plot(t,hi,color="#226892",lw=2,label="Upper continuation")
    ax.plot(t,lo,color="#AA5129",lw=2,label="Lower continuation")
    ax.plot(t,values("upper","gust"),"--",color="#252836",lw=1.6,label="Crop-only Gustafsson")
    ax.set(ylabel="Filtered amplitude / input", title="32 samples  ·  fourth order  ·  cutoff 0.06 × Nyquist")
    ax.legend(frameon=False,fontsize=9,ncols=2)
    bx.plot(t,np.abs(hi-lo)/2,color="#553675",lw=2,label="Half the reference difference")
    bx.axhline(0.01,ls=":",color="#617068",label="0.01 tolerance")
    bx.set(xlabel="Sample index in the crop",ylabel="Worst-history\nerror lower bound",xlim=(0,31))
    bx.legend(frameon=False,fontsize=9)
    for a in (ax,bx):
        a.grid(axis="y",alpha=.18)
        a.spines[["right","top"]].set_visible(False)
    fig.savefig(target,dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study",type=Path,default=Path("evidence/study"))
    parser.add_argument("--out",type=Path,default=Path("evidence/twins.png"))
    args=parser.parse_args()
    draw(args.study,args.out)
