"""Publication-style figures rendered headlessly from actual rows of the study."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, RED, GREEN, INK = "#235e94", "#ba5147", "#137666", "#202d39"
plt.rcParams.update({"axes.spines.top":False, "axes.spines.right":False,
                     "axes.labelcolor":INK, "text.color":INK, "font.size":10,
                     "axes.titlelocation":"left","axes.titleweight":"bold"})


def trace_figure(d, result, trials, grid, profile, path):
    fig, (ax, fit) = plt.subplots(2,1, figsize=(10,6.4), layout="constrained",
                                  gridspec_kw={"height_ratios":[1.6,1]})
    fig.suptitle(f"One simulated staircase   ·   {d.trials} trials   ·   seed {result['seed']}",
                 x=.03, ha="left", fontsize=16, weight="bold")
    t, x = np.array([(r.trial,r.level) for r in trials]).T
    ax.step(t,x,where="post",color=INK,lw=1.15,alpha=.8)
    for yes,color,marker,label in [(True,BLUE,"o","Correct"),(False,RED,"x","Incorrect")]:
        match = [bool(r.correct)==yes for r in trials]
        ax.scatter(t[match],x[match],color=color,s=27,marker=marker,label=label,zorder=3)
    for attr,marker,edge,label in [("reversal","s",GREEN,"Executed reversal"),("blocked","v",RED,"Blocked command")]:
        match = [bool(getattr(r,attr)) for r in trials]
        ax.scatter(t[match],x[match],marker=marker,s=83,facecolors="none",edgecolors=edge,
                   linewidths=1.1,label=label,zorder=4)
    ax.axhline(d.threshold, color=GREEN,ls="--",lw=1.4,label="True threshold")
    ax.set(xlabel="Presentation",ylabel="Stimulus level (u)")
    ax.grid(axis="y",alpha=.18)
    ax.legend(ncols=3, fontsize=8, loc="upper center", bbox_to_anchor=(.5,1.24),frameon=False)
    fit.plot(grid,profile-profile.max(),color=BLUE)
    fit.axvline(d.threshold,color=GREEN,ls="--",label=f"True {d.threshold:g}")
    if result["mle_est"] is not None:
        fit.axvline(result["mle_est"],color=BLUE,ls=":",label=f"Likelihood {result['mle_est']:.2f} ({result['mle_status']})")
    if result["reversal_est"] is not None:
        fit.axvline(result["reversal_est"],color=RED,ls="-.",label=f"Reversals {result['reversal_est']:.2f}")
    fit.set(xlabel="Candidate threshold (u)",ylabel="Log likelihood\nrelative to peak")
    fit.legend(fontsize=9,loc="lower center",frameon=False)
    fig.savefig(path,dpi=130)
    plt.close(fig)


def study_figure(rows,path):
    factors=list(dict.fromkeys(r["fit_multiplier"] for r in rows))
    groups=[[r for r in rows if r["fit_multiplier"]==m] for m in factors]
    size=len(groups[0])
    fig,axes=plt.subplots(1,len(groups)+1,figsize=(4.1+3.35*len(groups),2.3+.36*size),
                          squeeze=False,sharey=True,layout="constrained")
    axes=axes[0]
    fig.suptitle("Threshold error and experimental limits",x=.02,ha="left",weight="bold",fontsize=16)
    ypos=np.arange(size)
    for ax, group, factor in zip(axes,groups,factors):
        ax.axvline(0, color=INK, lw=.8)
        for i,r in enumerate(group):
            if r["delta"] is None:
                continue
            color=INK
            if r["ci_high"] is not None and r["ci_high"]<0:
                color=BLUE
            elif r["ci_low"] is not None and r["ci_low"]>0:
                color=RED
            if r["ci_low"] is not None:
                ax.hlines(i,r["ci_low"],r["ci_high"],color=color,lw=2)
            ax.plot(r["delta"],i,"o",ms=4,color=color)
        ax.set_title(f"Fit slope = {factor:g} × true",fontsize=11)
        ax.set_xlabel("RMSE: likelihood − reversals (u)\n95% paired bootstrap interval",fontsize=9)
        ax.grid(axis="x",alpha=.15)
    axes[0].set_yticks(ypos,[f"{r['threshold']:g}   /   {r['trials']}   /   {r['step']:g}" for r in groups[0]])
    axes[0].set_ylabel("True threshold (u)  /  trials  /  step (u)")
    axes[0].invert_yaxis()
    ax=axes[-1]
    base=groups[0]
    ax.barh(ypos-.15,[100*(r["lower_rate"]+r["upper_rate"]) for r in base],height=.28,color=GREEN,label="Fit at limit")
    ax.barh(ypos+.15,[100*r["reversal_missing"] for r in base],height=.28,color=RED,label="No reversal estimate")
    ax.set_title(f"Limits at fit slope ×{factors[0]:g}",fontsize=11)
    ax.set_xlabel("Share of all staircases (%)",fontsize=9)
    ax.set_xlim(0,100)
    ax.legend(loc="upper center", bbox_to_anchor=(.5,-.12),frameon=False,fontsize=8)
    fig.savefig(path,dpi=135)
    plt.close(fig)
