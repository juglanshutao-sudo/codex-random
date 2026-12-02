"""Rebuild the figure from actual trial and event data. Optional Matplotlib."""
import csv
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

root = Path(__file__).resolve().parents[1] / "evidence"
trials = json.loads((root/"study/trials.json").read_text())
rows = {(r["case"],r["policy"]):r for r in trials}
policies = ["rr", "drr-300", "drr-900", "drr-3600"]
labels = ["RR", "DRR 300", "DRR 900", "DRR 3600"]
colors = ["#7a4142","#076a79","#34918b","#97601d"]
fig, (left, right) = plt.subplots(1, 2, figsize=(10.8, 4.2), layout="constrained")
for policy, label, color in zip(policies, labels, colors):
    row = rows["backlog-ABC",policy]
    points = [0]
    lag = [0]
    sent = dict.fromkeys("ABC",0)
    with gzip.open(root/"study"/row["ledger"],"rt", newline="") as f:
        for event in csv.DictReader(f):
            start = int(event["start"])
            end = min(36000,int(event["end"]))
            if start >= end:
                break
            flow = event["flow"]
            other_min = min(v for f, v in sent.items() if f != flow)
            crossing = other_min - sent[flow]
            if 0 < crossing < end - start:
                points.append(start + crossing)
                lag.append((start + crossing)/3 - other_min)
            sent[flow] += end-start
            points.append(end)
            lag.append(end/3 - min(sent.values()))
    left.plot(points, lag, color=color, label=label, linewidth=1.6)
    right.plot(range(1,5),rows["sparse",policy]["probe_wait_ticks"],marker="o",
               linestyle="--" if policy=="rr" else "-", color=color, label=label,
               zorder=5 if policy=="rr" else 2, markerfacecolor="none" if policy=="rr" else color)
left.set(title="Continuous backlog · order ABC", xlabel="Service time (ticks)",
         ylabel="Largest flow lag (bytes)")
right.set(title="Sparse arrivals · four probes", xlabel="Probe number",
          ylabel="Queueing delay (ticks)", xticks=[1,2,3,4])
left.xaxis.set_major_formatter(FuncFormatter(lambda x, pos:f"{x/1000:g}k"))
for ax in (left,right):
    ax.grid(axis="y",alpha=.23)
    ax.spines[["top","right"]].set_visible(False)
    ax.set_ylim(bottom=0)
right.legend(frameon=False,fontsize=9)
fig.savefig(root/"study.png",dpi=160)
