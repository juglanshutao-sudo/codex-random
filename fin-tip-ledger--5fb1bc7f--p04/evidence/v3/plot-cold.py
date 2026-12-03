"""生成已交付的冷基底算例印样。命令行参数为新图片路径。"""
import sys
from pathlib import Path
from dataclasses import replace
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from fin_model import Case,compute
from ledger import read_json

out=root/"evidence/v3/cold-one-percent"
c=Case.parse(read_json(out/"band_request.json")["case"])
report=read_json(out/"bands.json")
bounds=report["intervals"]["corrected"]
ink,blue,red,muted="#1f323b","#176381","#ad4a26","#4e6167"
fig,axes=plt.subplots(1,2,figsize=(10.8,4.8))
fig.subplots_adjust(wspace=.28,left=.08,right=.97,bottom=.19,top=.73)
fig.text(.075,.91,"Cold-base fin",size=22,weight="bold",color=ink)
fig.text(.075,.82,"Signed heat-rate error relative to the convective-tip solution   ·   mL = 0.3   ·   Bi = 0.035",size=11,color=muted)
for ax,lo,hi in [(axes[0],0,1.4),(axes[1],.92,1.06)]:
    x=[lo+(hi-lo)*i/280 for i in range(281)]
    rows=[compute(replace(c,h_tip_W_m2K=c.h_side_W_m2K*r),profile=False)[0] for r in x]
    ax.plot(x,[100*r["err_corrected"] for r in rows],c=red,lw=2.4,label="Corrected length")
    ax.axhline(0,c=muted,lw=.7)
    ax.set_xlim(lo,hi)
    ax.set_xlabel("Tip / side heat-transfer coefficient",fontsize=10)
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(colors=muted)
    if ax==axes[0]:
        ax.plot(x,[100*r["err_adiabatic"] for r in rows],c=blue,lw=2.1,label="Adiabatic tip")
        ax.axvline(report["rho_equal_accuracy"],c=muted,ls=":",lw=1)
        ax.text(report["rho_equal_accuracy"]+.025,44,"Equal absolute error",fontsize=9,color=muted)
        ax.legend(loc="lower left",fontsize=8)
        ax.set_ylabel("Heat-rate error (%)")
    else:
        ax.axhspan(-1,1,color="#dcebdc",zorder=-2)
        for edge in [bounds["lower"],bounds["upper"]]:
            ax.axvline(edge,c=muted,ls=":",lw=1)
        ax.scatter([bounds["lower"],bounds["upper"]],[1,-1],c=red,s=35,zorder=3)
        ax.text(.923,-2.37,"Green band: ±1% error",fontsize=9,color=muted,
                bbox=dict(facecolor="white",edgecolor="none",pad=1))
        ax.set_ylim(-2.6,2.6)
        ax.set_ylabel("Corrected-length error (%)")
fig.savefig(sys.argv[1],dpi=145)
