"""All positions are millimetres in the same face-up print coordinate frame."""
import re
import math
from PIL import Image, ImageDraw
import numpy as np

W,H=152,178
RIDGE="M 0 66 C 8 64 14 54 22 56 C 26 58 27 62 31 59 L 43 48 Q 46 46 50 51 L 64 63 Q 68 67 72 63 L 82 56 Q 85 55 88 58 L 96 64 Q 100 66 104 61 L 119 48 Q 122 45 125 48 L 137 56 Q 142 59 152 50"
SHORE="M 0 86 C 11 86 15 84 27 87 S 47 91 54 87 Q 62 82 67 82 L 73 77 L 80 78 L 83 75 L 86 76 L 86 72 Q 90 73 94 68 L 97 65 Q 100 69 106 70 L 106 74 L 110 75 L 113 72 L 116 74 L 120 73 L 120 69 Q 127 69 133 62 Q 137 66 143 65 L 143 71 L 152 67"
WATER="M 0 96 C 11 96 16 94 26 97 S 45 100 58 98 S 70 95 81 96 S 96 97 105 94 S 134 92 152 89"
BOAT="M 20 121 Q 25 124 34 125 L 41 125 L 44 119 Q 47 111 54 110 Q 66 108 77 109 Q 89 109 92 117 L 94 122 L 106 120 Q 113 119 121 113 Q 120 121 116 125 Q 108 135 92 137 Q 68 140 44 138 Q 29 137 23 130 Q 21 127 20 121 Z"
WINDOW="M 48 124 Q 50 117 55 116 Q 68 114 78 115 Q 85 115 87 122 Q 69 124 48 124 Z"
SUN="M 57 32 C 57 40.284 50.284 47 42 47 C 33.716 47 27 40.284 27 32 C 27 23.716 33.716 17 42 17 C 50.284 17 57 23.716 57 32 Z"
EDGES=dict(ridge=RIDGE,shore=SHORE,water=WATER,boat=BOAT,window=WINDOW,sun=SUN)
PARTS=[
 (1,'风天','Sky',(10,17),'A'), (2,'日轮','Disc',(42,25),'B'),
 (3,'远岭','Range',(46,71),'B'),(4,'埠岸','Shore',(125,82),'A'),
 (5,'潮面','Tide',(14,150),'B'),(6,'渡船','Ferry',(65,131),'A'),
 (7,'篷窗','Opening',(67,119),'B')]
# Sample shared paths once; maps and cutter never introduce a second boundary.
def points(path):
    tok=iter(re.findall(r'[A-Za-z]|-?\d+(?:\.\d+)?',path))
    out=[]; last=np.zeros(2); ctrl=None
    def pt(): return np.array([float(next(tok)),float(next(tok))])
    for op in tok:
        if op=='M': last=pt(); out.append(tuple(last)); continue
        if op=='Z': out.append(out[0]); continue
        if op=='L':
            last=pt();out.append(tuple(last));ctrl=None;continue
        a=last; b=2*a-ctrl if op=='S' else pt()
        if op=='Q': c=pt(); d=None; nxt=c; ctrl=None
        else: c=pt();d=pt();nxt=d;ctrl=c
        count=max(5,math.ceil((np.linalg.norm(a-b)+np.linalg.norm(b-c)+(np.linalg.norm(c-d) if d is not None else 0))/.45))
        for t in np.linspace(0,1,count+1)[1:]:
            u=1-t
            p=u*u*a+2*u*t*b+t*t*c if op=='Q' else u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d
            out.append(tuple(p))
        last=nxt
    return out
P={k:points(v) for k,v in EDGES.items()}
def labels(scale):
    im=Image.new('L',(W*scale,H*scale),1);d=ImageDraw.Draw(im)
    def poly(x,i):d.polygon([(round(a*scale),round(b*scale)) for a,b in x],fill=i)
    for k,i in [('ridge',3),('shore',4),('water',5)]:poly(P[k]+[(W,H),(0,H)],i)
    for k,i in [('sun',2),('boat',6),('window',7)]:poly(P[k],i)
    return np.array(im)
# V1 raises the far ridge four millimetres to clear the eaves' narrow neck.
P['ridge']=[(x,y-4) for x,y in P['ridge']]
# Preserve a band of uncut sky between the lifted ridge and the disc.
P['sun']=[(x,y-7) for x,y in P['sun']]
