"""Generate the listening sheet, paired cue excerpts and numerical reading from the released scene."""
from pathlib import Path
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from render import ROOT, load_materials, position, project

FS=24000
S=json.loads((ROOT/"score.json").read_text())
T=np.arange(15*FS)/FS
D,_=load_materials(S,ROOT/"materials")
STEMS={e["id"]:{k:project(S,e,l,D[e["id"]],T) for k,l in S["listeners"].items()} for e in S["events"]}

def db(x):
    return 10*math.log10(max(np.mean(x*x),1e-15))

def cues(out):
    segments=[]
    notes=[]
    for event,start,length in [("steps",7.72,1.2),("buckle",4,1.16),("door",7,1.18),("wheels",13.20,1.56)]:
        for label in "AB":
            sample=STEMS[event][label][round(start*FS):round((start+length)*FS)].copy()
            ramp=np.linspace(0,1,round(.012*FS))
            sample[:len(ramp)] *= ramp[:,None]
            sample[-len(ramp):] *= ramp[::-1,None]
            at=sum(map(len,segments))/FS
            notes.append(f"{event:7} {label}  cue {at:>5.2f}–{at+length:>5.2f} s  | scene {start:>5.2f}–{start+length:>5.2f} s")
            segments.extend((sample,np.zeros((round((.28 if label=='A' else .55)*FS),2))))
    wavfile.write(out/"compare.wav",FS,np.rint(np.concatenate(segments)*32767).astype("<i2"))
    (out/"compare-cues.txt").write_text("\n".join(notes)+"\n")

def metrics(out):
    rows=["窗口 stereo RMS A / B (dBFS)  |  mono RMS A / B  |  A-B stereo / mono dB"]
    for name,start,end in [("steps",.1,3.2),("steps",10.3,13.5),("buckle",4,5.45),("door",7,8.22),("wheels",9,10),("wheels",13.5,14.8)]:
        a,b=[STEMS[name][key][round(start*FS):round(end*FS)] for key in "AB"]
        va,vb,ma,mb=(db(x) for x in (a,b,a.mean(axis=1),b.mean(axis=1)))
        rows.append(f"{name} {start:.2f}-{end:.2f}: {va:.2f} / {vb:.2f} | {ma:.2f} / {mb:.2f} | {va-vb:+.2f} / {ma-mb:+.2f}")
    for k in "AB":
        _,pcm=wavfile.read(ROOT/"demo"/f"side-{k}.wav")
        normalized=pcm.astype(float)/32767
        rows.append(f"{k} channel RMS {db(normalized[:,0]):.2f} {db(normalized[:,1]):.2f} dBFS, peaks {np.abs(normalized).max(axis=0)}, full-scale samples {np.sum(abs(normalized)>=1)}")
    out.write_text("\n".join(rows)+"\n")

def sheet(out,font_path):
    W,H=1400,1860
    paper="#f4efe1"; ink="#172b2d"; muted="#4c5c58"; a_col="#00675b"; b_col="#973c29"
    img=Image.new("RGB",(W,H),paper); draw=ImageDraw.Draw(img)
    faces={}
    def txt(x,y,value,size=25,color=ink,anchor=None):
        if size not in faces:
            faces[size]=ImageFont.truetype(font_path,size)
        draw.text((x,y),value,font=faces[size],fill=color,anchor=anchor)
    def line(coords,color=ink,width=2):
        draw.line(coords,fill=color,width=width)
    txt(78,47,"末班车   /   声音调度单",30)
    txt(1320,53,"立体声   ·   00′15″",26,muted,"ra")
    line((78,115,1320,115),ink,4)
    txt(75,141,"门合上以后",89)
    txt(80,280,"在月台上，最后三步朝车门去了。在车厢里，最后三秒几乎全是车轮。",31)
    txt(80,339,"同一场告别的两份证词",25,muted)
    line((80,403,1320,403))
    txt(80,437,"听者的位置",38)
    txt(80,508,"平面投影 · 横轴沿站台，单位为米",24,muted)
    left,right=155,1260
    def sx(x): return left+(x+8)/22*(right-left)
    for v in [-8,-4,0,4,8,12]:
        x=sx(v); line((x,595,x,852),"#d7d3c3",2); txt(x,856,str(v),21,muted,"ma")
    def sy(y): return 722-y*54
    line((left,sy(0),right,sy(0)),"#9a9181",3)
    txt(right,sy(0)-40,"车门线",22,muted,"ra")
    e=S["events"][0]; pos=position(S,e,T[::480])
    line([(sx(x),sy(y)) for x,y in pos],"#8f8872",5)
    txt(sx(-6),sy(1.55)-48,"脚步由西向东",23,muted)
    for label,color in (("A",a_col),("B",b_col)):
        l=S["listeners"][label]
        arr=position(S,l,np.arange(0,15.01,.05))
        line([(sx(x),sy(y)) for x,y in arr],color,8)
        for time in ([0] if label=="A" else [0,9,12,15]):
            x,y=position(S,l,np.array([time]))[0]; xx,yy=sx(x),sy(y)
            draw.ellipse((xx-7,yy-7,xx+7,yy+7),fill=color)
        if label=="A":
            txt(sx(.1)+17,sy(2.5)-25,"A  月台 / 驻足",26,color)
        else:
            txt(sx(3.3),sy(-1.28)-50,"B  车厢 / 随车东行",26,color)
            txt(sx(13.5),sy(-1.28)+11,"15 s",21,color,"ma")
    line((80,931,1320,931))
    txt(80,959,"四件事，两次抵达",39)
    txt(80,1021,"每一对上下分别为 A 月台和 B 车厢。条高为 0.05 秒双声道 RMS，共用 −65 至 −10 dBFS 刻度。",23,muted)
    x0,x1=302,1315
    for j,ev in enumerate(S["events"]):
        y=1116+j*136
        txt(80,y-6,ev["name"],28)
        txt(80,y+39,f'{ev["start"]:02d} s   发声',21,muted)
        for index,(k,col) in enumerate((("A",a_col),("B",b_col))):
            base=y+40+index*39
            txt(257,base-27,k,21,col)
            line((x0,base,x1,base),"#cfcabb",1)
            power=np.mean(STEMS[ev["id"]][k].reshape(300,-1,2)**2,axis=(1,2))
            levels=np.clip((10*np.log10(np.maximum(power,1e-15))+65)/55,0,1)
            for i,h in enumerate(levels):
                if h:
                    xx=x0+i/300*(x1-x0)
                    line((xx,base,xx,base-34*h),col,3)
    for sec in [0,4,7,9,15]:
        xx=x0+sec/15*(x1-x0); txt(xx,1664,f"{sec} s",21,muted,"ma")
    line((80,1722,1320,1722))
    txt(80,1747,"复听",26)
    txt(175,1749,"在 7.72 秒门锁落稳后，还有人向它走去。试把左右声道合在一起再听一次。",25)
    img.save(out,optimize=True)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=p.parse_args()
    cues(ROOT/"demo")
    metrics(ROOT/"docs/evidence/levels.txt")
    sheet(ROOT/"demo/listening-sheet.png",args.font)
