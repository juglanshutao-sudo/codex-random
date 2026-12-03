"""Render the archived default stress study as an exportable result figure."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

project = Path(__file__).resolve().parents[2]
with (project/"evidence/stress/rates.csv").open() as f:
    study = {r["method"]:r for r in csv.DictReader(f)}
series = [
    ("fixed", "Predeclared position"),
    ("chosen_min","Choose lowest of three"),
    ("chosen_max","Choose highest of three"),
    ("independent_device","Independent offsets, device target"),
    ("shared_device","Shared offset, device target"),
    ("shared_latent","Shared offset, latent target"),
    ("bounded_latent","Add known bias bound, latent target")]
fig, ax = plt.subplots(figsize=(8.6,4.9))
y = [7,6,5,3,2,1,0]
for pos,(key,_) in zip(y,series):
    row=study[key]
    rate,lo,hi,exact=(float(row[k]) for k in ("rate","ci_low","ci_high","analytic"))
    color="#29667F" if pos>=5 else "#A04627"
    ax.errorbar(rate,pos-.07,xerr=[[rate-lo],[hi-rate]],color=color,fmt="o",ms=5,capsize=3)
    ax.scatter(exact,pos+.09,edgecolor="#222",facecolor="white",marker="D",s=22,zorder=4)
    ax.text(1.015,pos,f"{exact:.2%}",va="center",fontsize=9,color="#333")
ax.axvline(.95,color="#555",ls=":", lw=1)
ax.axhline(4,color="#BBB",linewidth=.6)
ax.set(yticks=y,yticklabels=[label for _,label in series],xlim=(.43,1.105),ylim=(-.55,7.65))
ax.xaxis.set_major_formatter(PercentFormatter(1,0))
ax.set_xticks([.5,.6,.7,.8,.9,1.])
ax.grid(axis="x",alpha=.13)
ax.spines[["top","right","left"]].set_visible(False)
ax.tick_params(axis="y",length=0)
ax.text(1.015,7.48,"Exact",weight="bold",fontsize=9)
ax.set_xlabel("Probability that the upper limit covers 95% of the target population")
fig.subplots_adjust(left=.34,right=.98,top=.83,bottom=.23)
fig.text(.025,.94,"Choosing a position or sharing a calibration changes the guarantee",weight="bold",fontsize=13)
fig.text(.025,.88,"60 batches × 3 readings   |   Within-batch correlation 0.5   |   Calibration offset ±0.10",fontsize=10)
fig.text(.025,.065,"Diamonds and labels give exact probabilities. Dots and bars show 30,000 paired trials and pointwise 95% intervals.",fontsize=8)
fig.savefig(project/"demo/v3/selection-calibration.png",dpi=160)
