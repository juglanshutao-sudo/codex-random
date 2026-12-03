"""Engrave the event table on one landscape sheet. Chinese font: Noto Sans CJK."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
from matplotlib import pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE = Path(__file__).resolve().parent

VOICE_NAMES = {"wood":"木击", "skin":"鼓皮", "clay":"陶击", "shell":"壳片", "reed":"簧片",
               "seed":"籽响", "buoy":"浮标", "breath":"气声", "bell":"钟音"}

def position(value):
    fraction = Fraction(float(value)).limit_denominator(24)
    if abs(float(fraction)-value) > 1e-6:
        return f"{value:.4g}"
    if fraction.denominator == 1:
        return str(fraction.numerator)
    if fraction.denominator in (2,4):
        return f"{float(fraction):g}"
    return str(fraction)

def positions(values):
    values = sorted(set(values))
    if not values:
        return "无"
    text = "、".join(position(v) for v in values[:7])
    return text if len(values)<=7 else f"{text}…（共 {len(values)} 处）"

def chapter_caption(cell, events):
    pulse = [e for e in events if e["role"]=="pulse"]
    answer = [e for e in events if e["role"]=="answer"]
    if cell:
        maximum = max(cell["pulse"])
        accents = [i for i,v in enumerate(cell["pulse"]) if v>0 and v>=.70*maximum]
        response = [b for b,v in cell["responses"] if v>0]
        left = VOICE_NAMES.get(cell["lead"],cell["lead"])+"重音 "+positions(accents)
        right = VOICE_NAMES.get(cell["answer"],cell["answer"])
    else:
        # Old renders did not record the score's accent weights. Their actual
        # performed events still identify voices and answer positions.
        voice=pulse[0]["voice"]
        left=VOICE_NAMES.get(voice,voice)+"主拍"
        response=[round(float(e["beat"])%8,6) for e in answer if float(e["level"])>0]
        voice=answer[0]["voice"] if answer else ""
        right=VOICE_NAMES.get(voice,voice)
    return left+"     /     "+right+"应答 "+positions(response)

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
    title=meta.get("piece_title","永动的潮拍 / Tempo Undertow").split(" / ",1)
    label(.065,.922,title[0],26)
    if len(title)>1:
        label(.30,.930,title[1].upper(),12)
    label(.935,.939,"聆听谱  /  立体声",12,ha="right")
    label(.066,.873,"横轴为时间，纵轴为每秒拍数。主拍用绿点，应答用朱点，点径表示力度。",11)
    label(.066,.840,"八拍从 0 开始计数。重音列出谱中达到本章最强拍 70% 的位置；应答可落在拍间。",10)
    cells=meta.get("cells",[None]*len(meta["chapters"]))
    lead = float(next(e['hz'] for e in events if e['role']=='pulse' and e['layer']=='0'))
    for j,(begin,title) in enumerate(meta["chapters"]):
        top = .786-.231*j
        label(.066,top,title,15)
        chapter_events=[e for e in events if int(e["chapter"])==j+1]
        label(.935,top+.003,chapter_caption(cells[j],chapter_events),10,ha="right")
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
    fig.savefig(output,metadata={"Title":" / ".join(title)+" — 聆听谱","Creator":"listening_score.py",
                                  "CreationDate":None, "ModDate":None})
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=HERE/"media")
    p.add_argument("--out",type=Path,default=HERE/"media"/"listening-score.pdf")
    p.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=p.parse_args()
    engrave(args.folder,args.out,args.font)
