"""Read the release tracks and draw a time-aligned score at two scales."""
import argparse
import json
import os
import tempfile
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "p12-brush-mpl"))
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from scipy.signal import stft
import numpy as np
from audit import read, TRACKS

ROOT = Path(__file__).resolve().parents[1]
font_file = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
font = FontProperties(fname=str(font_file)) if font_file.exists() else FontProperties(family="sans-serif")
paper, ink, accent = "#f2eee5", "#233b3c", "#a34731"
cmap = LinearSegmentedColormap.from_list("bristles",["#192c33","#335457","#65918b","#d6bb8b","#fff0b4"])


def label(ax, x, y, value, size=10, color=ink, **kw):
    return ax.text(x,y,value,fontsize=size,fontproperties=font,color=color,transform=ax.transAxes,**kw)


def main(root):
    score = json.loads((ROOT/"score/bridge.json").read_text())
    fs = score["rate"]
    data = {k:read(root/v)[1]/32768 for k,v in TRACKS.items()}
    fig = plt.figure(figsize=(12.8,9.2),facecolor=paper)
    grid = fig.add_gridspec(7,1, height_ratios=[.8,1.5,.67,1,1,1,.3],
                            left=.16,right=.93,top=.96,bottom=.05,hspace=.34)
    title = fig.add_subplot(grid[0]); title.axis("off")
    label(title,0,.73,"刷子过桥时的口哨",25)
    label(title,0,.12,"时间谱   /   以 32,000 Hz 单声道成品反读。竖线标明删除区间。",11)
    top = fig.add_subplot(grid[1],facecolor=paper)
    for j,(k,color) in enumerate([("brush",accent),("cut",ink)]):
        frames = np.array_split(data[k],1600)
        hi = np.array([np.max(abs(f)) for f in frames])
        hi /= max(hi)*2.8
        t = (np.arange(len(hi))+.5)*32/len(hi)
        top.fill_between(t,j-hi,j+hi,color=color,linewidth=0)
    top.set(xlim=(0,32),ylim=(-.52,1.86),yticks=[0,1],xticks=[0,5,10,15,21,25,32])
    top.set_yticklabels(["扫刷","口哨"],fontproperties=font)
    for i,(a,b,tit) in enumerate(score["acts"]):
        top.text((a+b)/2,1.64,tit,ha='center',fontsize=10,fontproperties=font,color=ink)
        if i:
            top.axvline(a,color=ink,lw=.6)
    for g,a,b,_ in score["gaps"]:
        top.axvspan(a,b,color=accent,alpha=.16,lw=0)
        top.text((a+b)/2,-.49,g,ha="center",size=7,color=accent)
    top.spines[['top','left','right']].set_visible(False)
    top.tick_params(colors=ink,labelsize=9,length=2)
    intro = fig.add_subplot(grid[2]); intro.axis("off")
    label(intro,0,.48,"桥心的第三声回刷  /  G4",16)
    label(intro,0,-.02,"同窗、同色阶。两道白线之间相隔 0.30 秒。频率轴为 Hz，时间轴为成曲秒数。",10)
    start,end=13.27,14.57
    for j,(key,title) in enumerate([("full","底稿\n实奏旋律"),("cut","独奏\n静默缺口"),("mix","成曲\n刷声占位")]):
        ax = fig.add_subplot(grid[3+j],facecolor=paper)
        f,t,z=stft(data[key][round(start*fs):round(end*fs)],fs,nperseg=384,
                   noverlap=352,window="hann",boundary=None,padded=False)
        band = f<=3500
        db = 20*np.log10(np.maximum(abs(z[band]),1e-8))
        img=ax.pcolormesh(t+start,f[band],db,shading='auto',cmap=cmap,vmin=-75,vmax=-21,rasterized=True)
        for x in [13.77,14.07]:
            ax.axvline(x,color=paper,alpha=.8,lw=1,ls='--')
        ax.set(xlim=(start,end),ylim=(0,3200),yticks=[800,2400],xticks=[13.3,13.5,13.77,14.07,14.3,14.5])
        ax.set_ylabel(title,fontproperties=font,rotation=0,va="center",ha="right",labelpad=16,color=ink)
        ax.tick_params(axis='both',colors=ink,labelsize=9,length=2,labelbottom=j==2)
        ax.spines[:].set_visible(False)
    footer = fig.add_subplot(grid[6]); footer.axis("off")
    label(footer,0,.05,"完整缺口的起止样本与逐段能量见 cuts.csv。",9)
    cax=fig.add_axes([.73,.049,.20,.012])
    bar=fig.colorbar(img,cax=cax,orientation='horizontal',ticks=[-75,-48,-21])
    bar.ax.tick_params(labelsize=8)
    bar.ax.set_title("STFT magnitude / dBFS",fontsize=8,color=ink,pad=3)
    dest=root/"score/timeline.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(dest,dpi=135,facecolor=paper)
    plt.close(fig)


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=ROOT)
    main(ap.parse_args().root)
