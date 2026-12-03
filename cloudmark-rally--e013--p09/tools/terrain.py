"""Draw the original fictional chart. No downloaded terrain, fonts or tiles."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1005, 657
Y, X = np.mgrid[0:H, 0:W]
x, y = X / W, Y / H
z = np.zeros((H,W))
# Two ridges and a wide, sinuous drainage basin.
for cx,cy,amp,rx,ry in [(.18,.14,1.1,.28,.20),(.35,-.08,.82,.19,.33),(.90,.10,.65,.26,.18),(.87,.78,1.2,.24,.27),(.14,.93,.65,.3,.21),(.53,.58,.28,.16,.16)]:
    z += amp*np.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
z += .07*np.sin(13*x+8*y)+.032*np.cos(27*x-12*y)+.025*np.sin(21*y+18*x)+.012*np.cos(51*x-23*y)
river=.45+.13*np.sin(6.0*x+.5)+.036*np.sin(16*x-.3)
z -= .22*np.exp(-((y-river)/.078)**2)
norm=np.clip((z+.14)/1.38,0,1)
palette=np.array([[219,222,192],[207,215,177],[193,205,163],[180,195,149],[198,201,161],[215,208,170],[236,222,187],[244,233,202]])
v=norm*(len(palette)-1)
i=v.astype(int)
rgb=palette[i]*(1-(v-i))[...,None]+palette[np.minimum(i+1,len(palette)-1)]*(v-i)[...,None]
# A soft optical relief plus close-set contour ink.
dy,dx=np.gradient(z);rgb+=np.clip(1200*(dy+dx),-12,12)[...,None]
si=z/.043
edge=np.abs(si-np.rint(si))
stroke=np.maximum(0,1-edge/.13)*(.24 + .22*(np.rint(si).astype(int)%4==0))
rgb=rgb*(1-stroke[...,None])+np.array([89,107,76])*stroke[...,None]
rng=np.random.default_rng(12)
rgb+=rng.normal(0,1.9,(H,W,1))
im=Image.fromarray(np.uint8(np.clip(rgb,0,255))).convert('RGB')
d=ImageDraw.Draw(im)
pts=[(i,round(H*(.45+.13*math.sin(6*i/W+.5)+.036*math.sin(16*i/W-.3)))) for i in range(W)]
d.line(pts,fill=(129,153,137),width=7);d.line(pts,fill=(172,197,176),width=4)
for ox,oy in [(.08,.18),(.42,.02),(.82,.94)]:
    end=min(.97,ox+.25); p=[]
    for k in range(128):
        t=k/127; xx=ox+(end-ox)*t
        yy=oy+(pts[int(end*(W-1))][1]/H-oy)*t+.013*math.sin(9*t)
        p.append((int(W*xx),int(H*yy)))
    d.line(p,fill=(143,165,142),width=2)
out=Path(__file__).resolve().parents[1]/'assets'/'valley.webp'
out.parent.mkdir(exist_ok=True)
im.save(out,quality=87,method=6)
