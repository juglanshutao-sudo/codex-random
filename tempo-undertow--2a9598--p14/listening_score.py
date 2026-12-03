"""Engrave the event table on one landscape sheet. Chinese font: Noto Sans CJK."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = Path(__file__).resolve().parent

def engrave(folder, output, font):
    face = font_manager.FontProperties(fname=font)
    ink, dry, echo, rule = "#1e3337", "#176864", "#bd5a3d", "#b5c9c6"
    def label(x,y,string,size,**kw):
        fig.text(x,y,string,fontproperties=face,fontsize=size,color=kw.pop("color",ink),**kw)
    with (folder/"events.csv").open() as f:
        events = list(csv.DictReader(f))
    meta = json.loads((folder/"render.json").read_text())
    period=meta["period"]
    fig = plt.figure(figsize=(11.7,8.3),facecolor="#faf8ef")
    label(.065,.922,"永动的潮拍",28)
    label(.258,.930,"TEMPO UNDERTOW",12)
    label(.935,.939,"聆听谱  /  立体声",12,ha="right")
    label(.066,.873,"每个点是一记起音。横读时间，竖读每秒拍数。深绿色为主拍，朱色为应答；点越大，起音越重。",11)
    desc = ["木击八拍分作三、三、二。低鼓从缝隙里探出，声场逐渐打开。",
            "陶音在左边发问，右边的壳片在半拍与四分之三拍上应答。",
            "簧声延长；听两组三连音逐次收细，最后的浮标留出四秒余响。"]
    lead = float(next(e['hz'] for e in events if e['role']=='pulse' and e['layer']=='0'))
    for j,(begin,title) in enumerate(meta["chapters"]):
        top = .786-.231*j
        label(.066,top,title,15)
        label(.935,top+.003,desc[j],10,ha="right")
        ax=fig.add_axes([.105,top-.156,.83,.134],facecolor='none')
        ax.set_ylim(-2.2,2.1)
        ax.set_xlim(begin,begin+3*period)
        for k in range(-2,2):
            for n in range(3):
                a=begin+n*period
                ax.plot([a,a+period],[k,k+1],color=rule,lw=.4,zorder=0)
        for role,color in (("pulse",dry),("answer",echo)):
            selected=[e for e in events if e["chapter"]==str(j+1) and e["role"]==role and float(e["level"])>.025]
            t=[float(e["second"]) for e in selected]
            q=np.log2(np.array([float(e["hz"]) for e in selected])/lead)
            size=[.45+16*float(e["level"])**1.3 for e in selected]
            ax.scatter(t,q,s=size,c=color,linewidths=0,alpha=.80 if role=="pulse" else .88)
        for n in range(4):
            ax.axvline(begin+n*period,color=rule,lw=.65,zorder=-1)
        ax.set_yticks([-1,0,1],[f"{lead/2:.2f}",f"{lead:.2f}",f"{2*lead:.2f}"])
        ticks=np.arange(4)*period+begin
        ax.set_xticks(ticks,[f"{x:g}s" for x in ticks])
        ax.tick_params(axis="both",labelsize=8,length=0,pad=3,colors=ink)
        for spine in ax.spines.values():
            spine.set_visible(False)
    label(.066,.040,"竖线标出换层。沿斜线从左下跟到右上，在竖线处接向右侧同高度的下一层。",10)
    label(.935,.040,f"{meta['root_hz']:.3f} Hz  /  每圈 {period:g} s",10,ha="right")
    fig.savefig(output,metadata={"Title":"永动的潮拍 / Tempo Undertow — 聆听谱","Creator":"listening_score.py",
                                  "CreationDate":None, "ModDate":None})
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=HERE/"media")
    p.add_argument("--out",type=Path,default=HERE/"media"/"listening-score.pdf")
    p.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=p.parse_args()
    engrave(args.folder,args.out,args.font)
