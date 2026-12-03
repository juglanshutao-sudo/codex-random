"""Compare each band against every other band in the opposite half at fixed phase."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pulsefold import ratio


def pair_metrics(row, ref):
    common=np.isfinite(row) & np.isfinite(ref)
    n=int(common.sum())
    # A partially sampled phase interval can hide a peak or create spurious
    # agreement. Show how many bins were available and suppress that correlation.
    if n != len(row) or np.all(row == row[0]) or np.all(ref == ref[0]):
        return n,None
    x,y=row-row.mean(),ref-ref.mean()
    norm=np.linalg.norm(x)*np.linalg.norm(y)
    return n,float(np.clip((x@y)/norm,-1.,1.)) if norm > 0 else None


def agreement(run,f,freq,good):
    i=run["dms"].index(run["focus"])
    sums,counts=f["band_half_sum"][i],f["band_half_count"][i]
    profiles=ratio(sums,counts)
    records=[]
    for g in range(run["bands"]):
        group=f["group"]==g
        # Exclude the tested band; use the opposite half even when most of
        # the pulse is carried by this band. A one-band observation has no template.
        others=np.arange(run["bands"])!=g
        other_sum=sums[:,others].sum(1)
        other_count=counts[:,others].sum(1)
        refs=ratio(other_sum,other_count)[::-1]
        row=dict(subband=g,low_channel_mhz=float(freq[group].min()),high_channel_mhz=float(freq[group].max()),
                 kept_channels=int(np.count_nonzero(group & good)),total_channels=int(np.count_nonzero(group)))
        for h,name in enumerate(("first","second")):
            n,r=pair_metrics(profiles[h,g],refs[h])
            row[name+"_valid_samples"]=int(counts[h,g].sum())
            row[name+"_common_bins"]=n
            row[name+"_zero_lag_pearson"]=r
        records.append(row)
    return profiles,records


def export_band_agreement(out,run,f,freq,good):
    profiles,records=agreement(run,f,freq,good)
    with (out/"band-agreement.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    phase=(np.arange(run["bins"])+.5)/run["bins"]
    centered=profiles.copy()
    for row in centered.reshape(-1,run["bins"]):
        ok=np.isfinite(row)
        if ok.any(): row[ok]-=np.median(row[ok])
    finite=centered[np.isfinite(centered)]
    lo,hi=(finite.min(),finite.max()) if finite.size else (-1.,1.)
    spread=max(1e-8,hi-lo)
    colors=["#075f61","#bc592f"]
    bg="#f7f4ec"
    for start in range(0,len(records),12):
        shown=records[start:start+12]
        height=2.0+.68*len(shown)
        fig=plt.figure(figsize=(10,height),facecolor=bg,layout="constrained")
        gs=fig.add_gridspec(len(shown)+2,2,width_ratios=[3,1],height_ratios=[.85]+[1]*len(shown)+[.76])
        title=fig.add_subplot(gs[0,:]); title.axis("off")
        title.text(0,.93,f"{run['source']}   /   Subband repeatability",fontsize=17,weight="bold",color="#172c35",va="top")
        title.text(0,.2,f"DM {run['focus']:.5g}  ·  No phase shift fitted",fontsize=10,color="#405661")
        for j,rec in enumerate(shown):
            g=rec["subband"]
            ax=fig.add_subplot(gs[j+1,0],facecolor=bg)
            rax=fig.add_subplot(gs[j+1,1],facecolor=bg)
            ax.axhline(0,color="#b3b7ac",lw=.6)
            for h,key in enumerate(("first","second")):
                ax.plot(phase,centered[h,g],color=colors[h],linewidth=.9,alpha=.9)
                value=rec[key+"_zero_lag_pearson"]
                if value is not None:
                    rax.plot(value,.66-h*.32,"o",ms=6,color=colors[h])
                else:
                    rax.text(0,.66-h*.32,"n/a",color=colors[h],fontsize=7)
            ax.set_xlim(0,1); ax.set_ylim(lo-.05*spread,hi+.05*spread)
            ax.set_ylabel(f"{rec['low_channel_mhz']:.1f}–{rec['high_channel_mhz']:.1f} MHz\n{rec['kept_channels']}/{rec['total_channels']} ch",
                          rotation=0,ha="right",va="center",labelpad=9,size=8)
            ax.set_yticks([])
            ax.set_xticks([0,.25,.5,.75,1])
            rax.set_ylim(0,1); rax.set_xlim(-1.04,1.04); rax.set_yticks([]); rax.set_xticks([-1,0,1])
            rax.grid(axis="x",color="#b3b7ac",lw=.6)
            for panel in (ax,rax):
                panel.tick_params(length=2,labelsize=8,labelbottom=j==len(shown)-1)
                for spine in panel.spines.values(): spine.set_visible(False)
            if j==len(shown)-1:
                ax.set_xlabel("Rotation phase (turn)  ·  same intensity scale in each band",size=9)
                rax.set_xlabel("Zero-lag Pearson r",size=9)
        foot=fig.add_subplot(gs[-1,:]); foot.axis("off")
        foot.text(0,.72,"●  First half",color=colors[0],fontsize=9)
        foot.text(.15,.72,"●  Second half",color=colors[1],fontsize=9)
        foot.text(0,.12,"Traces show channel-RMS intensity above the row median. Each dot compares its trace to all other bands in the opposite half.",fontsize=8,color="#405661")
        name="band-agreement.png" if start==0 else f"band-agreement-{1+start//12:02d}.png"
        fig.savefig(Path(out)/name,dpi=135,facecolor=bg)
        plt.close(fig)
