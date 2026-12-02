"""Render four registered examples, using signed winding to color open bands."""
import argparse
from fractions import Fraction as F
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from geometry import prepare, read_contours, winding_at
from study import cases

COLORS = {-1:"#e98156",1:"#a8d6cc",2:"#14756d"}
LABELS = {"nested-same":"Nested squares","nested-reversed-inner":"Inner reversed",
          "bow-tie":"Crossing lobes","star":"Five-tip star"}


def draw(path):
    fig, axes = plt.subplots(1,4,figsize=(10,3.2))
    for ax, (name,_,raw) in zip(axes,(row for row in cases() if row[0] in LABELS)):
        contours = read_contours({"contours":raw})
        lines, heights = prepare(contours)
        for low,high in zip(heights,heights[1:]):
            mid = (low+high)/2
            active = {line.x(mid):line for line in lines if line.bottom<mid<line.top}
            xs = sorted(active)
            for x0,x1 in zip(xs,xs[1:]):
                w = winding_at(contours,((x0+x1)/2,mid))
                if not w:
                    continue
                left,right = active[x0],active[x1]
                xx = [left.x(low),right.x(low),right.x(high),left.x(high)]
                ax.fill(list(map(float,xx)),list(map(float,[low,low,high,high])),
                        color=COLORS[w],linewidth=0)
        for ring in contours:
            xx,yy = zip(*ring,ring[0])
            ax.plot(list(map(float,xx)),list(map(float,yy)),color="#263c3c",lw=1.4)
        ax.set_aspect("equal"); ax.margins(.10); ax.axis("off")
        ax.set_title(LABELS[name],fontsize=11)
    fig.suptitle("Where do the fill rules disagree?",fontsize=16,fontweight="bold")
    fig.legend(handles=[Patch(facecolor=c,label=("w = +2   disagreement" if k==2 else f"w = {k:+d}"))
                        for k,c in COLORS.items()],
               loc="lower center",ncol=3,frameon=False)
    fig.subplots_adjust(left=.015,right=.985,bottom=.16,top=.77,wspace=.16)
    fig.savefig(path,dpi=150,metadata={"Software":"Winding Fill Census"})
    plt.close(fig)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    draw(parser.parse_args().output)
