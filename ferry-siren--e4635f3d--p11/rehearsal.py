"""A second score leaf and matched listening excerpts for the sound of one revolution."""
from xml.etree import ElementTree as ET

import numpy as np


def passage(score):
    knots = score["speed"]
    plateaus = [(v, end-start, start) for (start,v),(end,next_v) in zip(knots,knots[1:])
                if v>0 and v==next_v and end-start>=.1]
    if plateaus:
        speed, span, start = max(plateaus, key=lambda p:(p[0],p[1],-p[2]))
        return start, min(2,span), speed, True
    length = min(2,score["duration"])
    center = max(knots,key=lambda p:p[1])[0]
    start = max(0,min(center-length/2,score["duration"]-length))
    return start,length,float(np.interp(start,*np.transpose(knots))),False


def study_audio(stems, mix, pans, start, length, rate):
    begin, end = round(start*rate), round((start+length)*rate)
    part = stems[begin:end].astype(float)
    sources = [part[:,i:i+1]*pans[i] for i in range(3)] + [mix[begin:end].astype(float)]
    ramp = np.minimum(1,np.minimum(np.arange(len(part)),np.arange(len(part))[::-1])/max(1,rate*.012))
    silence = np.zeros((round(rate*.35),2),dtype=np.int16)
    fragments,offsets=[],[]
    position=0
    for i,source in enumerate(sources):
        if i:
            fragments.append(silence)
            position+=len(silence)
        offsets.append(position/rate)
        fragments.append(np.rint(source*ramp[:,None]).astype(np.int16))
        position+=len(source)
    return np.concatenate(fragments),offsets


def stamp(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def rehearsal_leaf(score, axes, start, length, speed, constant, phase, offsets):
    paper, ink, quiet, fine = "#f4efdf", "#193b42", "#4f625d", "#bcbcab"
    root=ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="300mm",height="200mm",
                    viewBox="0 0 1200 800",role="img",**{"aria-labelledby":"ttl details"})
    ET.SubElement(root,"title",id="ttl").text=score["title"]+" · 一转分谱"
    ET.SubElement(root,"desc",id="details").text="将每圈通孔展开成气流开度，从同一录音时间分次独听三声部和合奏。"
    def element(kind,**attrs):
        return ET.SubElement(root,kind,{k.replace("_","-"):str(v) for k,v in attrs.items()})
    def text(x,y,words,size=16,color=ink,**attrs):
        el=element("text",x=x,y=y,fill=color,font_size=size,
                   font_family=attrs.pop("family","Noto Sans CJK SC,sans-serif"),**attrs)
        el.text=words
    def rule(x1,y1,x2,y2,color=fine,**attrs):
        element("line",x1=x1,x2=x2,y1=y1,y2=y2,stroke=color,**attrs)
    element("rect",width=1200,height=800,fill=paper)
    text(48,42,score["title"]+"   /   声部排练",15,quiet)
    text(1152,42,"FERRY SIREN    /    STUDY LEAF",14,quiet,text_anchor="end")
    rule(48,61,1152,61,ink)
    text(48,123,"一转怎样成为和音",45,family="Noto Serif CJK SC,serif",font_weight=700)
    text(1152,117,f"原曲 {stamp(start)}–{stamp(start+length)} 秒",22,quiet,text_anchor="end")
    text(48,171,"同一枚轴的三圈通孔沿圆周展开。曲线高度表示喷口向空气开放的比例。",19)
    observation="匀速" if constant else "起点瞬时"
    text(48,203,f"{observation}每秒 {stamp(speed)} 转。录音片段从 {stamp(phase)}° 开始；谱格自 0° 顺读。",17,quiet)
    x0,x1=268,1136
    def pos(a): return x0+(x1-x0)*float(a)/360
    for angle in range(0,361,45):
        x=pos(angle)
        rule(x,246,x,518, fine,stroke_dasharray="3 5")
        text(x,240,f"{angle}°",14,quiet,text_anchor="middle")
    for i,(ring,(angles,flow)) in enumerate(zip(score["rings"],axes)):
        y=314+91*i
        color=ring["color"]
        centers=np.sort(ring["degrees"])
        gaps=np.diff(np.r_[centers,centers[0]+360])
        equal=np.allclose(gaps,360/len(gaps),atol=1e-6,rtol=0)
        text(48,y-32,ring["name"],25,color,font_weight=700)
        rate=len(centers)*speed
        desc=f"等距 · {stamp(rate)} Hz" if equal and rate else f"平均每秒 {stamp(rate)} 个孔"
        text(48,y-5,desc,16,quiet)
        coords=" ".join(f"{pos(a):.2f},{y-44*o:.2f}" for a,o in zip(angles,flow))
        element("polygon",points=f"{x0},{y} {coords} {x1},{y}",fill=color,opacity=".22")
        element("polyline",points=coords,fill="none",stroke=color,stroke_width=2.2)
        rule(x0,y,x1,y,color)
        if not equal:
            g=int(np.argmax(gaps)); a=centers[g]
            b=a+gaps[g]
            pieces=[(a,min(360,b))]
            if b>360: pieces.append((0,b-360))
            for left,right in pieces:
                rule(pos(left),y+9,pos(right),y+9,color,stroke_width=2)
                for z in (left,right): rule(pos(z),y+5,pos(z),y+13,color)
            text(x1,y+24,f"最长孔心间距 {stamp(gaps[g])}°",14,color,text_anchor="end")
    rule(48,548,1152,548,ink)
    text(48,590,"分轨听辨",26,family="Noto Serif CJK SC,serif",font_weight=700)
    text(250,587,"播放 study.wav。四次听到同一小段，依次为三条分轨和原声合奏。",18)
    for i,name in enumerate([r["name"] for r in score["rings"]]+["合奏"]):
        x=48+278*i
        color=score["rings"][i]["color"] if i<3 else ink
        text(x,646,stamp(offsets[i])+" 秒",17,quiet)
        text(x,694,name,31,color,font_weight=700)
        rule(x,712,x+246,712,color,stroke_width=3)
    text(48,753,"三个独奏保留原谱声像与原录音电平。每段之间留白 0.35 秒，首尾各作 12 毫秒淡化。",16,quiet)
    return ET.tostring(root,encoding="unicode")+"\n"
