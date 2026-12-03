"""Render the registered first example and recovery outcomes."""
import csv
import gzip
import os
from pathlib import Path
from tempfile import TemporaryDirectory

temp_config = TemporaryDirectory()
os.environ.setdefault("MPLCONFIGDIR", temp_config.name)
os.environ.setdefault("XDG_CACHE_HOME", temp_config.name)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parent / "results"
with (root / "summary.csv").open() as file:
    summary = list(csv.DictReader(file))
with gzip.open(root / "demo_spectra.csv.gz", "rt") as file:
    demos = [r for r in csv.DictReader(file) if r["cadence"] == "wide" and r["band"] == "far"]
with (root / "demo_curves.csv").open() as file:
    f0 = next(float(r["true_frequency"]) for r in csv.DictReader(file) if r["cadence"] == "wide" and r["band"] == "far")

fig, (a, b) = plt.subplots(2, 1, figsize=(9, 7.6), layout="constrained", gridspec_kw={"height_ratios": [1.2, 1]})
truth_color, alias_color = "#00786F", "#D88A26"
colors = [truth_color, alias_color, "#9C6C9F", "#D8DBDB"]
ypos = np.array([0, 1, 2.7, 3.7, 5.4, 6.4])
texts = []
for block, cadence in enumerate(["narrow", "wide", "regular"]):
    for method_num, method in enumerate(["gls", "interpolated"]):
        r = next(row for row in summary if (row["cadence"], row["method"], row["band"]) == (cadence, method, "far"))
        loc = ypos[2*block + method_num]
        left = 0
        for key, color in zip(["truth", "daily_alias", "other", "miss"], colors):
            val = 100 * int(r[key]) / int(r["n"])
            a.barh(loc, val, left=left, height=.78, color=color, label=key if loc == 0 else None)
            if val >= 13:
                a.text(left + val/2, loc, f"{val:.0f}%", ha="center", va="center", color="white" if key == "truth" else "black", fontsize=9)
            left += val
        texts.append(({"narrow":"1 h/night", "wide":"8 h/night", "regular":"Every 6 h"}[cadence]) + "  /  " + ("GLS" if method == "gls" else "Interpolated"))
a.set_yticks(ypos, texts)
a.set_xlim(0,100)
a.invert_yaxis()
a.set_xlabel("Share of all 1,024 injections per row (%)")
a.set_title("A   Where the strongest peak lands", loc="left", fontweight="bold")
a.legend(["True frequency", "Daily alias", "Other peak", "Below cutoff"], loc="upper center", bbox_to_anchor=(.50,-.21), ncol=4, fontsize=9, frameon=False)
for method, color, label in [("gls",truth_color,"GLS"),("interpolated","#7C4A18","Interpolated")]:
    rows = [r for r in demos if r["method"] == method]
    b.plot([float(r["frequency"]) for r in rows], [float(r["power"])/float(r["cutoff"]) for r in rows], label=label, color=color, linewidth=1.4)
b.axhline(1,color="#767676",ls=":",lw=1,label="Detection cutoff")
for freq, label in [(f0-1, "True − 1/day"), (f0, "True")]:
    b.axvline(freq,color="#8B8B8B",ls="--", lw=1)
    b.text(freq+.018,.97,label,transform=b.get_xaxis_transform(),fontsize=9,va="top")
b.set_xlim(0,1.875)
b.set_xlabel("Candidate frequency (cycles per day)")
b.set_ylabel("Power / method cutoff")
b.set_title("B   First preselected example, 8 h/night", loc="left", fontweight="bold")
b.legend(loc="upper right", frameon=False)
for ax in (a,b):
    ax.spines[["top","right"]].set_visible(False)
fig.suptitle("Nightly sampling and a 1.24–1.44 cycles/day signal", fontsize=16)
fig.savefig(root / "recovery.png", dpi=145, metadata={"Software":"night-window"})
