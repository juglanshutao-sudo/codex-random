"""Static observing sheet; the same colour and intensity axes apply to every trial."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize

from pulsefold import ratio, off_bins


def plot_report(path, run, fold, freq):
    dms,bins=run["dms"],run["bins"]
    phase=(np.arange(bins)+.5)/bins
    mask=off_bins(bins,run["off_window"])
    cmap=LinearSegmentedColormap.from_list("observatory",["#192840","#244755","#61a795","#d8e99e","#fff6bf"])
    cmap.set_bad("#e4ded4")
    def centered(s,c):
        a=ratio(s,c)
        for row in a.reshape(-1,bins):
            off=row[mask & np.isfinite(row)]
            if len(off):
                row-=np.mean(off)
        return a
    band=centered(fold["band_sum"],fold["band_count"])
    time=centered(fold["time_sum"],fold["time_count"])
    prof=centered(fold["band_sum"].sum(1),fold["band_count"].sum(1))
    finite=np.concatenate([band[np.isfinite(band)],time[np.isfinite(time)]])
    low,high=np.quantile(finite,[.03,.994])
    scale=Normalize(low,max(low+1e-9,high))
    fig,axes=plt.subplots(3,len(dms),squeeze=False,figsize=(max(7,3.45*len(dms)),7.7),height_ratios=(1,1.4,1.4))
    fig.patch.set_facecolor("#f7f4ec")
    fig.subplots_adjust(left=.075,right=.92,bottom=.14,top=.81,wspace=.18,hspace=.23)
    fig.text(.075,.945,"PULSE FOLD  /  OBSERVATION SHEET",color="#447168",size=10,weight="bold")
    fig.text(.075,.885,run["source"],size=23,color="#172c35",weight="bold")
    fig.text(.075,.842,f"{run['duration_s']:.2f} s    ·    P = {run['period_s']:.10g} s    ·    {run['good_channels']} / {len(freq)} channels    ·    {bins} phase bins",size=10,color="#425660")
    sorted_freq=np.sort(freq)
    width=abs(run['header']['foff']) or 1
    groups=np.array_split(sorted_freq,run["bands"])
    edges=np.array([g[0]-width/2 for g in groups]+[groups[-1][-1]+width/2])
    phase_edges=np.linspace(0,1,bins+1)
    tedges=np.ceil(np.arange(run["subintegrations"]+1)*run["spectra"]/run["subintegrations"])*run["header"]["tsamp"]
    for i,dm in enumerate(dms):
        ax=axes[0,i]
        ax.set_facecolor("#f7f4ec")
        ax.set_title(f"DM {dm:.4g}"+("   •" if dm==run["focus"] else ""),loc="left",size=12,color="#195b57",fontweight="bold")
        a,b=run["off_window"]
        for left,right in ([(a,b)] if a<b else [(0,b),(a,1)]):
            ax.axvspan(left,right,color="#b3cdc0",alpha=.48,linewidth=0)
        ax.plot(phase,prof[i],lw=1.45,color="#203b49")
        all_finite=prof[np.isfinite(prof)]
        pad=max(np.ptp(all_finite)*.07,1e-8)
        ax.set_ylim(all_finite.min()-pad,all_finite.max()+pad)
        for row,img,yedges in [(1,band[i],edges),(2,time[i],tedges)]:
            im=axes[row,i].pcolormesh(phase_edges,yedges,img,cmap=cmap,norm=scale,shading="flat",rasterized=True)
        for j in range(3):
            a=axes[j,i]
            a.set_xlim(0,1)
            a.set_xticks([0,.25,.5,.75,1])
            a.tick_params(length=2,labelsize=8,color="#848e89",labelcolor="#405661")
            if j<2: a.tick_params(labelbottom=False)
            if i: a.tick_params(labelleft=False)
            for spine in a.spines.values():
                spine.set_color("#afb6ac")
        axes[2,i].set_xlabel("Rotation phase (turn)",size=9)
    for row,label in enumerate(["Intensity\n(channel RMS)","Frequency (MHz)","Elapsed time (s)"]):
        axes[row,0].set_ylabel(label,size=9)
    bar=fig.colorbar(im,cax=fig.add_axes([.939,.14,.009,.403]))
    bar.ax.tick_params(labelsize=8)
    fig.text(.075,.05,"Shaded interval: fixed off-pulse window.   Heatmaps: mean channel intensity above each row's off-pulse level.   •  Selected DM.",fontsize=8,color="#425660",wrap=True)
    fig.savefig(path,dpi=130,facecolor=fig.get_facecolor())
    plt.close(fig)
