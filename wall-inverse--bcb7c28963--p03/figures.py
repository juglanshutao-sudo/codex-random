"""Render the measured residual fields and paired outcomes for the report."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from thermal import CUTOFF, SAMPLES


def draw(out, grid, surfaces, paired):
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10,
                         "axes.spines.top":False, "axes.spines.right":False})
    fig, axes = plt.subplots(1, 3, figsize=(11.6, 4.8), sharey=True)
    fig.subplots_adjust(left=.085, right=.985, top=.77, bottom=.23, wspace=.12)
    fig.text(.085,.93, "Which materials can explain the same readings?", size=19, weight="bold")
    fig.text(.085,.855, "Eight magnitude readings   /   synthetic plaster   /   noise realization 0", color="#404d58")
    titles = {"single":"24 h only", "near":"24 h + 18 h", "wide":"24 h + 6 h"}
    for ax, (d, delta) in zip(axes,surfaces.items()):
        mesh = ax.pcolormesh(grid.k, grid.c, np.minimum(delta.T,40), shading="nearest",
                             cmap="cividis_r", vmin=0, vmax=40, rasterized=True)
        ax.contour(grid.k,grid.c,delta.T,levels=[CUTOFF],colors=["#ef7145"],linewidths=2)
        ax.scatter(*SAMPLES['plaster'], marker='+', c='black', linewidths=1.5, s=85)
        ax.set(xscale="log",yscale="log",title=titles[d], xlabel="k  [W m⁻¹ K⁻¹]")
        ax.set_xticks([.15,.3,.6,1.2],labels=["0.15","0.30","0.60","1.20"])
        ax.set_yticks([.4,.7,1.3,2.5],labels=["0.4","0.7","1.3","2.5"])
        ax.minorticks_off()
    axes[0].set_ylabel("Volumetric heat capacity  [MJ m⁻³ K⁻¹]")
    cbax = fig.add_axes([.11,.08,.21,.025])
    cb=fig.colorbar(mesh, cax=cbax, orientation='horizontal',ticks=[0,20,40])
    cb.set_ticklabels(["0","20","≥40"])
    fig.text(.34,.077,"Δχ²",size=11)
    legend=[Line2D([],[],color="#ef7145",lw=2,label="Compatible boundary (Δχ² = 5.991)"),
            Line2D([],[],color="black",marker="+",ls="none",label="Generating parameters")]
    fig.legend(handles=legend,loc="center right",bbox_to_anchor=(.99,.09),ncol=2,frameon=False)
    fig.savefig(out/"ridge.png",dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1,2,figsize=(9.6,4.2))
    fig.subplots_adjust(left=.085,right=.97,top=.75,bottom=.19,wspace=.32)
    fig.text(.085,.9,"Paired gains across 96 noise realizations",size=17,weight="bold")
    for ax, (field, title, gate) in zip(axes, [
            ("area_ratio","Compatible area fraction ratio",.30),
            ("span_ratio","Unseen 3 h log-span ratio",.50)]):
        for idx, sample in enumerate(SAMPLES):
            vals = [r[field] for r in paired if r['sample']==sample]
            ax.scatter(np.linspace(idx-.19,idx+.19,len(vals)),np.sort(vals),
                       c="#08776e",s=14,alpha=.7)
            ax.hlines(np.median(vals),idx-.28,idx+.28,color="#162d44",linewidth=2)
        ax.axhline(gate,color="#bb4e18",ls="--",lw=1.5,label="Registered threshold")
        ax.set(ylim=(0,gate*1.15),title=title,ylabel="Wide / single")
        ax.set_xticks(range(len(SAMPLES)),labels=SAMPLES.keys())
        ax.grid(axis="y",alpha=.2)
    fig.text(.085,.055,"Dots are paired replicates; dark bars mark medians. Smaller ratios indicate a tighter set.",size=9)
    fig.savefig(out/"paired.png",dpi=150)
    plt.close(fig)
