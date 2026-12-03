"""Draw listening score and unconditioned spectra from PCM, not synthesis parameters."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from scipy.io import wavfile
from render import MIX

ROOT=Path(__file__).resolve().parent
FS=48000
PAPER="#f7f4eb"
INK="#173032"
COLORS=("#a74a2b","#376f79","#174a3d")
# The plots fall back to English when a CJK font is unavailable.
FONT=next(iter(Path("/usr/share/fonts/opentype/noto").glob("NotoSansCJK-Regular.ttc")),None)
ZH=FONT is not None
if FONT:
    font_manager.fontManager.addfont(str(FONT))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(FONT)).get_name()
plt.rcParams.update({"figure.facecolor":PAPER,"axes.facecolor":PAPER,"axes.edgecolor":INK,
                     "text.color":INK,"axes.labelcolor":INK,"xtick.color":INK,"ytick.color":INK,
                     "axes.spines.top":False,"axes.spines.right":False,"axes.unicode_minus":False})

def score(notes,out):
    fig,axes=plt.subplots(3,1,figsize=(11,7.3))
    fig.subplots_adjust(left=.105,right=.958,bottom=.095,top=.815,hspace=.72)
    fig.text(.087,.946,"第三部在水下" if ZH else "The Submerged Third",fontsize=28,weight="bold")
    fig.text(.088,.891,"导听谱    /    线的位置是音高，浓淡表示送入合奏的强弱，淡底线保留未送入的乐谱。" if ZH
             else "Listening score     /     Horizontal lines follow written pitch and duration.",fontsize=11)
    chapters=("测深线","逆向渡口","灯灭以后") if ZH else ("Sounding line","Reverse crossing","After lights out")
    phrases_en=("Port call","Starboard reply","Waterline","Wake","Watchkeeper","Reverse","Ferry","Turn",
                "Two banks","Slip the rope","Below","Touch bottom")
    for j,ax in enumerate(axes):
        m=("I","II","III")[j]
        ns=[n for n in notes if n["movement"]==m]
        begin,end=int(ns[0]["start_sample"])/FS,int(ns[-1]["end_sample"])/FS
        prev=None
        for n in ns:
            phrase_notes = [v for v in ns if v["phrase"]==n["phrase"]]
            position = phrase_notes.index(n) + .5
            a,b=int(n["start_sample"])/FS,int(n["end_sample"])/FS
            for k,c in zip(("x_hz","y_hz","difference_hz"),COLORS):
                bus = ("x_hz","y_hz","difference_hz").index(k)
                gain = MIX[n["mix"]][bus]
                if n["mix"]=="recede" and bus<2:
                    gain *= 1-position/len(phrase_notes)
                if n["mix"]=="reveal" and bus==2:
                    gain *= min(1.,position/2)
                reference_gain = (.62,.61,1.26)[bus]
                gain = .14+.86*min(1.,gain/reference_gain)**.65
                ax.plot((a,b-.025),[float(n[k])]*2,color=c,linewidth=2.8 if k=="difference_hz" else 1.8,
                        alpha=gain,solid_capstyle="butt")
            if n["phrase"]!=prev:
                prev=n["phrase"]
                ax.axvline(a,color="#c7cabe",linewidth=.7)
                index=list(dict.fromkeys(x["phrase"] for x in notes)).index(prev)
                ax.text(a+.05,1030,prev if ZH else phrases_en[index],fontsize=8.5,ha="left")
        ax.set_title(f"{m}    {chapters[j]}      /      {round(begin)//60}:{round(begin)%60:02d}",loc="left",fontsize=12,pad=7)
        ax.set_xlim(begin,end+.08); ax.set_ylim(112,1350); ax.set_yscale("log")
        ax.set_yticks([150,400,900],["150","400","900"]); ax.minorticks_off()
        ax.grid(axis="y",linestyle=":",alpha=.30); ax.set_ylabel("Hz")
        ax.spines[["left","bottom"]].set_alpha(.35)
    labels=("左舷 X","右舷 Y","差频") if ZH else ("Port / X","Starboard / Y","Difference")
    for i,(label,color) in enumerate(zip(labels,COLORS)):
        fig.text(.61+i*.12,.947,label,color=color,fontsize=13,weight="bold")
    axes[-1].set_xlabel("全曲时间 / s" if ZH else "Time from opening / s")
    fig.savefig(out,dpi=155)
    plt.close(fig)

def spectra(stems,windows,out):
    data=[wavfile.read(stems/(k+".wav"))[1].astype(float)/32767 for k in ("x","y","product")]
    fig,axes=plt.subplots(3,1,figsize=(10,7.2))
    fig.subplots_adjust(left=.105,right=.955,bottom=.095,top=.84,hspace=.53)
    fig.text(.085,.946,"双边带实测" if ZH else "Sidebands in recorded PCM",fontsize=24,weight="bold")
    fig.text(.087,.889,"同一稳态窗  /  实线为乘积，虚线为两条干声的线性和。各窗使用相同的幅度标尺。"
             if ZH else "Same steady window   /   solid = product, dotted = linear sum. Common dBFS scale.",fontsize=10)
    for ax,window in zip(axes,windows):
        a,b=window["window_samples"]; win=np.hanning(b-a)
        def spec(v):
            return 20*np.log10(np.maximum(1e-8,2*abs(np.fft.rfft(v[a:b]*win))/win.sum()))
        freqs=np.fft.rfftfreq(b-a,1/FS)
        for v,c,style in ((data[0]+data[1],COLORS[0],"--"),(data[2],COLORS[2],"-")):
            ax.plot(freqs,spec(v),color=c,linestyle=style,linewidth=1.25)
        ax.set_xlim(50,1750); ax.set_ylim(-87,6); ax.set_yticks([-80,-40,0]); ax.set_ylabel("dBFS")
        for label,k in (("Δ","difference"),("Σ","sum")):
            f=window["frequencies_hz"][k][1]
            ax.annotate(f"{label}  {f:.1f}",(f,-15),xytext=(8,-1),textcoords="offset points",
                        color=COLORS[2],fontsize=9,weight="bold")
        ax.set_title(f"{window['movement']}     {a/FS:.3f} – {b/FS:.3f} s",loc="left",fontsize=11,pad=4)
        ax.grid(axis="y",linestyle=":",alpha=.4)
    axes[-1].set_xlabel("Hz")
    fig.savefig(out,dpi=145)
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stems",type=Path); p.add_argument("--evidence",type=Path,default=ROOT/"evidence")
    args=p.parse_args()
    score(list(csv.DictReader((args.evidence/"notes.csv").open())),args.evidence/"listening-score.png")
    spectra(args.stems,json.loads((args.evidence/"validation.json").read_text())["spectral_windows"],
            args.evidence/"sidebands.png")
