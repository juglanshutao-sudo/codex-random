"""Rebuild the depth audition plate using the shipped scene and actual renderer."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from demo import font
from depth_seams import compose, display, explain, write_json

BG="#111A20"
FG="#EDF2E9"
MUTED="#A4B4B7"
CYAN="#92DAD5"
ORANGE="#FFAE79"
W=1320
H=816


def backing(image):
    bg=Image.new("RGBA",image.size,(15,22,29))
    mask=ImageDraw.Draw(bg)
    for y in range(0,image.height,5):
        for x in range((y//5%2)*5,image.width,10):
            mask.rectangle((x,y,x+4,y+4),fill=(38,45,49))
    return Image.alpha_composite(bg,image).convert("RGB")


def build():
    root=Path("examples/station")
    paths=[root/(name+".deep.json.gz") for name in ("plate","mist","plume","sign")]
    cuts=[root/"fence.deep.json.gz"]
    im=Image.new("RGB",(W,H),BG)
    d=ImageDraw.Draw(im)
    def label(x,y,text,size,color=FG,bold=False,mono=False):
        d.text((x,y),text,font=font(size,bold,mono),fill=color,anchor="lt")
    label(38,27,"STATION 04  /  OPTICAL COMPOSITING",15,CYAN,True,True)
    label(38,63,"Depth seams",60,FG,True)
    label(974,45,"A DEPTH AUDITION",20,FG,True,True)
    label(974,79,"224 × 128  /  linear Rec.709",16,MUTED,False,True)
    d.line((38,137,1280,137),fill="#425158",width=1)
    descriptions=[("Before both volumes","Sign transmission  ","#FFA872"),
                  ("Inside both volumes","Sign transmission  ","#9BDBCF"),
                  ("Behind both volumes","Sign transmission  ","#A5B7CC")]
    xy=(64,47)
    middle=None
    log=[]
    for j,depth in enumerate([1,6,13]):
        w,h,pixels,depths=compose(paths,cuts,{"exit":depth-6})
        flat=np.array([__import__("deep").evaluate(p)[0] for p in pixels]).reshape(h,w,4)
        pic=backing(display(flat)).resize((398,228),Image.Resampling.NEAREST)
        x=38+j*422
        title,desc,tint=descriptions[j]
        label(x,159,f"Z  {depth:02d}.0",18,tint,True,True)
        label(x,189,title,24,FG,True)
        im.paste(pic,(x,229))
        px=x+round((xy[0]+.5)*398/w)
        py=229+round((xy[1]+.5)*228/h)
        d.ellipse((px-7,py-7,px+7,py+7),outline="#FFFFFF",width=1)
        d.line((px,py-12,px,py-8),fill="#FFFFFF")
        report=explain(w,h,pixels,xy,depths)
        T=next(s["transmission_in"] for s in report["steps"] if "exit" in s["ids"])
        label(x,475,desc+f"{T:.3f}",16,MUTED,False,True)
        log.append(dict(z=depth,sign_transmission=T,probe=report["linear_premultiplied_rgba"]))
        if depth==6:
            middle=report
    d.line((38,521,1280,521),fill="#425158",width=1)
    label(38,546,"RAY SECTION",15,CYAN,True,True)
    label(38,575,"Pixel (64, 47)",35,FG,True)
    label(770,552,"SAMPLE",14,MUTED,True,True)
    label(1050,552,"T IN",14,MUTED,True,True)
    label(1170,552,"T OUT",14,MUTED,True,True)
    left=180
    scale=33
    for i,(name,start,end,color) in enumerate([("MIST",2,10,CYAN),("PLUME",4,12,ORANGE),("EXIT",6,6,FG)]):
        y=652+i*34
        label(38,y-7,name,14,MUTED,True,True)
        x1,x2=left+start*scale,left+end*scale
        d.line((left,y,left+15*scale,y),fill="#37474F")
        if x1==x2:
            d.polygon([(x1,y-8),(x1+8,y),(x1,y+8),(x1-8,y)],fill=color)
        else:
            d.rectangle((x1,y-4,x2,y+4),fill=color)
    for z in [0,2,4,6,10,12,15]:
        label(left+z*scale-5,744,str(z),14,MUTED,False,True)
    for i,sample in enumerate(middle["steps"]):
        yy=591+i*28
        col=ORANGE if "exit" in sample["ids"] else (FG if sample["transmission_in"]>0 else MUTED)
        label(770,yy," + ".join(sample["ids"]),16,col,False,True)
        label(1050,yy,f"{sample['transmission_in']:.4f}",16,col,False,True)
        label(1170,yy,f"{sample['transmission_out']:.4f}",16,col,False,True)
    im.save("evidence/depth-audition.png")
    write_json(Path("evidence/depth-audition.json"),log)
    write_json(Path("examples/inserted/trace.json"),middle)


if __name__=="__main__":
    build()
