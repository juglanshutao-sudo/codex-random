"""Draw directly from the same model and numerical tables that feed CSV exports."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np
from thermo import boundaries, centered_energy

INK, TEAL, GOLD, ORANGE = "#182f39", "#14635e", "#efd9a5", "#d98c70"


def phase_figure(path, chis, probe, x):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": INK, "text.color": INK,
                         "axes.edgecolor": "#899691", "xtick.color": INK, "ytick.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.1))
    fig.subplots_adjust(left=.08, right=.98, top=.79, bottom=.24, wspace=.30)
    fig.patch.set_facecolor("#fbfaf5")
    for ax in axes:
        ax.set_facecolor("#fbfaf5")
        ax.set_xlim(0, 1)
        ax.set_xlabel("Mole fraction of B, x")
        ax.yaxis.set_major_locator(MaxNLocator(5))
    fig.suptitle("Where local curvature misses phase separation", x=.08, y=.968,
                 ha="left", size=20, weight="bold")
    ax, energy_ax = axes
    ax.set_title("Equilibrium and local stability", loc="left", fontsize=12, weight="bold")
    ymin, ymax = min(chis), max(chis)
    pad = .05 * max(ymax-ymin, .2)
    ax.set_ylim(ymin-pad, ymax+pad)
    ax.set_ylabel("Interaction parameter, χ")
    if ymax + pad > 2:
        c = np.linspace(max(2, ymin-pad), min(30, ymax+pad), 500)
        b = np.array([(r.binodal, r.spinodal) if (r := boundaries(v)) else (.5,.5) for v in c])
        ax.fill_betweenx(c,b[:,0],1-b[:,0], color=GOLD)
        ax.fill_betweenx(c,b[:,1],1-b[:,1], color=ORANGE)
        for side in (b, 1-b):
            ax.plot(side[:,0], c, color=TEAL, lw=2.3)
            ax.plot(side[:,1], c, color=INK, lw=1.5, ls="--")
    if ymin-pad <= 2 <= ymax+pad:
        ax.scatter([.5],[2],color=INK,s=18,zorder=4)
        ax.annotate("Critical point", (.5,2), xytext=(6,-12), textcoords="offset points", fontsize=8)
    chi = probe.chi
    ax.axhline(chi,color=INK,ls=":",lw=1)
    ax.scatter([x], [chi], s=31, color=INK,zorder=5)
    ax.legend(handles=[Line2D([],[],color=TEAL,label="Binodal"),Line2D([],[],color=INK,ls="--",label="Spinodal"),
                       Patch(facecolor=GOLD,label="Metastable"),Patch(facecolor=ORANGE,label="Unstable")],
              loc="upper center", bbox_to_anchor=(.5,-.23),frameon=False,ncol=2,fontsize=9)
    energy_ax.set_title(f"Free energy at χ = {chi:g}", loc="left", fontsize=12, weight="bold")
    grid = np.linspace(0, 1, 801)
    def energy(at):
        return centered_energy(at, chi) + chi/4 - np.log(2)
    energy_ax.plot(grid, energy(grid), color=INK, lw=2, label="Homogeneous")
    if probe.ref:
        a, b = probe.ref.binodal, 1-probe.ref.binodal
        energy_ax.plot([a,b],energy([a,b]),color=TEAL,lw=2.2,label="Common tangent")
        energy_ax.scatter([a,b],energy([a,b]),color=TEAL,s=26,zorder=4)
    state = probe.bulk(x)["continuous"]
    energy_ax.plot([x,x],[state["f_equilibrium"],state["f_hom"]], color="#a34e32", lw=2, ls=":")
    energy_ax.scatter([x],[state["f_hom"]],s=34,color=INK,zorder=5,label=f"Bulk x = {x:g}")
    if state["phases"] == 2:
        energy_ax.scatter([x],[state["f_equilibrium"]],s=34,facecolor="#fbfaf5",edgecolor=TEAL,zorder=5)
    energy_ax.set_ylabel("Mixing free energy, ΔG / RT")
    energy_ax.legend(loc="upper center",bbox_to_anchor=(.5,-.23),ncol=2,frameon=False,fontsize=9)
    fig.savefig(path,dpi=150,facecolor=fig.get_facecolor(),metadata={"Software":"miscibility-tangent"})
    plt.close(fig)
