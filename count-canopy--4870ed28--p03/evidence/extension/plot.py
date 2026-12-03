"""Render the figure from the archived CSVs; matplotlib is only needed here."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--font", type=Path, help="optional path to a CJK font")
args = parser.parse_args()
if args.font:
    from matplotlib.font_manager import fontManager
    fontManager.addfont(args.font)
    fontname = FontProperties(fname=args.font).get_name()
else:
    fontname = ["Noto Sans CJK JP", "Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC", "sans-serif"]
plt.rcParams.update({"font.family": fontname, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.labelcolor": "#32454b"})
with (HERE/"two-crossings.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream) if 2 <= int(r["depth"]) <= 11]
with (HERE/"rank-chances.csv").open() as stream:
    cell = next(r for r in csv.DictReader(stream) if r["scenario"] == "r08" and r["depth"] == "36")

fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
depths = [int(r["depth"]) for r in rows]
diffs = [float(r["delta_a_b"]) for r in rows]
ax.axhline(0, color="#839798", linewidth=0.9)
ax.plot(depths, diffs, color="#507174", linewidth=1.2)
ax.scatter(depths, diffs, color=["#186761" if d>0 else "#b65535" for d in diffs], zorder=3)
ax.set(title="等总量样例的两次翻转", xlabel="每组抽取的件数", ylabel="期望类别数差（A 减 B）",
       xticks=depths, ylim=(-0.095, 0.105))
ax.annotate("−1/4004", (10, diffs[-2]), xytext=(9.0, 0.028),
            arrowprops={"arrowstyle": "-", "color":"#899698"}, fontsize=9)
labels = ["A 少于 B","两组相同","A 多于 B"]
for i, key in enumerate(("lt","eq","gt")):
    exact = 100*float(cell[f"p_{key}"])
    observed = int(cell[f"mc_count_{key}"])/4
    bx.barh(i+0.15,exact,0.28,color="#186761",label="精确概率" if i==0 else None)
    bx.barh(i-0.15,observed,0.28,color="#c6d6d4",label="400 对观测频率" if i==0 else None)
    bx.text(exact+0.6,i+0.15,f"{exact:.1f}%",va="center",fontsize=9)
bx.set(title="各抽一次的结果（r=8，m=36）", xlabel="概率或频率（%）",
       yticks=range(3), yticklabels=labels, xlim=(0,64),ylim=(-0.45,2.65))
bx.invert_yaxis()
bx.legend(loc="lower right", frameon=False, fontsize=8)
fig.savefig(HERE/"comparison.png", dpi=160)
