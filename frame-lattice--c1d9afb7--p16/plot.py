"""Plot load path and conditioning using the captured CLI and benchmark results."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

def main():
    data = json.loads((HERE/"examples/three_joint.json").read_text())
    result = json.loads((HERE/"evidence/v1/three-joint.json").read_text())["cases"]["gravity"]
    with (HERE/"evidence/v1/sweep.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["case"]=="gravity"
                and float(r["E_multiplier"])==1 and r["condition"]]
    fig, (left,right) = plt.subplots(1,2,figsize=(10.5,4.5),layout="constrained")
    fig.suptitle("Frame Lattice   /   asymmetric three-joint truss", x=.03, ha="left", fontweight="bold")
    for name, member in data["members"].items():
        p, q = [data["nodes"][n] for n in member["nodes"]]
        axial = result["axial_N"][name]/1000
        color = "#1b7568" if axial>0 else "#9f4730"
        left.plot([p[0],q[0]],[p[1],q[1]],lw=3,color=color,marker="o")
        left.text((p[0]+q[0])/2,(p[1]+q[1])/2+.15,f"{name}   {axial:+.2f}",ha="center",
                  fontsize=9,bbox=dict(facecolor="white",edgecolor="none",pad=1))
    left.annotate("3 kN",(2,3.02),(2,4),ha="center",arrowprops=dict(arrowstyle="-|>",color="#27353b"))
    for x, val in ((0,2),(6,1)):
        left.annotate(f"{val} kN",(x,-.05),(x,-1.1),ha="center",arrowprops=dict(arrowstyle="-|>"))
    left.set(aspect="equal", xlim=(-.6,6.6),ylim=(-1.4,4.5),xlabel="x (m)",ylabel="y (m)",
             title="Axial forces (kN), tension positive")
    right.loglog([float(r["height_m"]) for r in rows],[float(r["condition"]) for r in rows],"o-",
                 color="#295776")
    right.axhline(1e8,ls="--",color="#9f4730",label="warning threshold")
    right.invert_xaxis()
    right.set(xlabel="Apex height (m), decreasing",ylabel="Condition number of free stiffness",
              title="Flattening at fixed span (6 m)")
    right.grid(alpha=.18)
    right.legend(frameon=False,fontsize=9)
    fig.savefig(HERE/"evidence/v1/load-path.png",dpi=150)
    plt.close(fig)

if __name__=="__main__":
    main()
