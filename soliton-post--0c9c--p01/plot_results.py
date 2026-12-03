"""Optional figure renderer (requires matplotlib). Reads committed measurement tables."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm


def main():
    directory = Path(__file__).resolve().parent / "evidence"
    with (directory / "recovery-summary.csv").open() as f:
        data = {(int(r["k"]),float(r["loss"]),int(r["extra_pct"]),r["mode"]):r
                for r in csv.DictReader(f)}
    fig = plt.figure(figsize=(10.8,5.2),layout="constrained")
    grid = fig.add_gridspec(1,2,width_ratios=(1.5,1))
    left,right = grid.subplots()
    pairs = [(loss,extra) for loss in (0.,.1,.3) for extra in (25,50,100)]
    ks = (8,24,64)
    delta = [[int(data[k,loss,e,"robust"]["peeled"])-int(data[k,loss,e,"ideal"]["peeled"])
              for loss,e in pairs] for k in ks]
    left.imshow(delta,cmap="PuOr",norm=TwoSlopeNorm(vmin=-32,vcenter=0,vmax=32),aspect="auto")
    for y, row in enumerate(delta):
        for x, value in enumerate(row):
            left.text(x,y,f"{value:+d}" if value else "0",ha="center",va="center",
                      color="white" if abs(value)>20 else "#20242a",fontsize=10)
    for line in (2.5,5.5):
        left.axvline(line,color="white",lw=3)
    left.set_yticks(range(3),ks)
    left.set_xticks(range(9),[f"+{e}" for _,e in pairs],fontsize=9)
    left.set_ylabel("Source blocks")
    left.set_xlabel("Extra packets sent (%)")
    top=left.secondary_xaxis("top")
    top.set_xticks([1,4,7],["0% loss","10% loss","30% loss"])
    top.tick_params(length=0,pad=6)
    left.set_title("Robust minus ideal\nLetters recovered by peeling",loc="left",pad=27)
    modes = ("robust","ideal","fixed-mix","cycle")
    palette = ("#196961","#deb47e")
    for y,mode in enumerate(modes):
        cell = data[64,.1,100,mode]
        a,b = (int(cell[n]) for n in ("peeled","hybrid"))
        right.barh(y,a,color=palette[0],height=.53,label="Peeling" if y==0 else None)
        right.barh(y,b-a,left=a,color=palette[1],height=.53,label="Linear rescue" if y==0 else None)
        right.text(a/2,y,str(a),ha="center",va="center",color="white",weight="bold")
        if b>a:
            right.text((a+b)/2,y,f"+{b-a}",ha="center",va="center",fontsize=8)
    right.set_xlim(0,99)
    right.set_yticks(range(4),("Robust","Ideal","Fixed mix","Cycle"))
    right.invert_yaxis()
    right.set_xlabel("Verified letters out of 96")
    right.set_title("Effect of the decoder\n64 blocks, 128 sent, 10% loss",loc="left")
    right.legend(loc="upper center",bbox_to_anchor=(.5,-.13),ncol=2,frameon=False)
    for axis in (left,right):
        axis.spines[["left","right","top","bottom"]].set_visible(False)
        axis.tick_params(length=0)
    fig.suptitle("Finite-budget LT recovery",ha="left",x=.02,fontsize=18,fontweight="bold")
    fig.savefig(directory/"finite-recovery.png",dpi=160)


if __name__ == "__main__":
    main()
