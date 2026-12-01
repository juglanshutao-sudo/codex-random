"""Optional research figure for a fixed V1 scenario and the complete trial table."""
import csv
import statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from thermograph import wave

base = Path(__file__).resolve().parent
rows = list(csv.DictReader((base/"evidence/v1/data/trials.csv").open()))
fig, axes = plt.subplots(1,2,figsize=(10,3.5),layout="constrained")
tr = wave("single",4)
times = [i/10 for i in range(800)]
ax = axes[0]
ax.axvspan(20,52,color="#e1e8ef",label="recording gap")
ax.plot(times,[tr.at(t) for t in times],color="#bb4430",label="analytic truth")
kept = [i for i in range(0,81,4) if not 20<i<52]
ax.plot(kept,[tr.at(t) for t in kept],"o--",ms=3,color="#176087",label="samples + linear")
ax.axhline(8,color="#555",ls=":",label="threshold")
ax.set(xlabel="Time (min)",ylabel="Temperature (°C)",title="One pulse fully inside a gap")
ax.legend(frameon=False,fontsize=8)
ax=axes[1]
for method,tag,color in [("hold","Prior sample","#665581"),("linear","Linear","#176087"),("pchip","PCHIP","#bb4430")]:
    lengths=[8,16,32,48]
    maes=[statistics.mean(abs(float(r["gap_error_min"])) for r in rows
          if r["method"]==method and int(r["hi_min"])-int(r["lo_min"])==w) for w in lengths]
    ax.plot(lengths,maes,marker="o",color=color,label=tag)
ax.set(xlabel="Gap length (min)",ylabel="Mean absolute time error (min)",title="315 paired windows per gap length",xticks=lengths)
ax.legend(frameon=False,fontsize=8)
fig.savefig(base/"evidence/v1/figure.png",dpi=160)
print("matplotlib",matplotlib.__version__)
