"""V0. Does a fan, knot and travelling erasure read at thumbnail scale?"""
from pathlib import Path
from math import cos, sin, pi
import json
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
W,H = 320,180
ink = Image.new("L", (W,H))
graph = ImageDraw.Draw(ink)
previous = {}
sheet = Image.new("RGB", (W*2,H*2), "white")
stats = []
def pos(t,j):
    spread=j/14
    if t < 0: return None
    if t < 4:
        u=t/4
        return .08+.24*u,.60-.13*sin(u*pi*1.64)*sin(pi*u)
    if t < 10:
        u=(t-4)/6
        return .32+.50*u,.60-.1*u+sin(pi*u)*(.22*sin(2*pi*u)+spread*.24)
    a=(t-10)*3.1
    return .68+.14*cos(a),.5+.22*sin(a)+spread*.09*sin(.6*a)
for k in range(528):
    t=k/24
    for j in range(-14,15):
        q=t-abs(j)*.18
        if (j!=0 and t<3+abs(j)*.19) or q>15.9: continue
        x,y=pos(q,j)
        p=(round(x*W),round(y*H))
        if j in previous: graph.line((previous[j],p), fill=180, width=1)
        previous[j]=p
    if 16<t<20:
        x=int((t-16)/4*W)
        graph.rectangle((x-2,0,x,H),fill=0)
    if k in (66,215,378,452):
        panel=Image.fromarray(245-(np.asarray(ink)*.85).astype('uint8'))
        col=len(stats)%2; row=len(stats)//2
        sheet.paste(panel.convert("RGB"),(col*W,row*H))
        stats.append({"seconds":round(t,3),"marked_fraction":round(float(np.mean(np.asarray(ink)>100)),4)})
sheet.save(ROOT/"v0.jpg")
(ROOT/"measurements.json").write_text(json.dumps(stats,indent=2)+"\n")
print(stats)
