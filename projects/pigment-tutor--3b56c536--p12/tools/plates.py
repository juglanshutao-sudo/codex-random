"""Original procedural proof plates. Geometry is created independently of tone."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
from pigment import ROOT

SIZE=(288,192)
def make(seed):
    rng=np.random.default_rng(seed)
    w,h=SIZE
    broad,thin=(Image.new("1",SIZE) for _ in range(2))
    b,l=ImageDraw.Draw(broad),ImageDraw.Draw(thin)
    for row in range(3):
        for col in range(4):
            cx=int(col*78+25+rng.integers(-13,14))
            cy=int(row*69+29+rng.integers(-9,10))
            angle=rng.uniform(0,2*np.pi)
            for k in range(6):
                a=angle+k*np.pi/3
                dx,dy=np.cos(a),np.sin(a)
                perp=np.array([-dy,dx])
                root=np.array([cx,cy])
                axis=np.array([dx,dy])
                poly=[root+axis*3,root+axis*11+perp*5,root+axis*19+perp*3,
                      root+axis*24,root+axis*17-perp*4,root+axis*9-perp*3]
                b.polygon([tuple(v) for v in poly],fill=1)
                l.line([(cx,cy),tuple(root+axis*30+perp*7)],fill=1,width=1)
            arc=[(cx+int(18*np.sin(t*.14+angle)),cy+t) for t in range(0,59,2)]
            l.line(arc,fill=1,width=1)
    broad,thin=np.array(broad,bool),np.array(thin,bool)
    yy,xx=np.indices((h,w))
    field=8*np.sin(xx/23+seed)+5*np.cos(yy/12)+rng.normal(0,5,(h,w))
    for _ in range(12):
        px,py=rng.uniform(0,w),rng.uniform(0,h)
        field-=rng.uniform(4,46)*np.exp(-((xx-px)**2/150+(yy-py)**2/35))
    hard=seed==59
    paper=np.array([190,168,139]) if hard else np.array([201,182,148])
    base=np.array([164,142,120]) if hard else np.array([124,129,103])+((seed%5)-2)*7
    if seed==23:
        base=np.array([160,150,123])
    if hard:
        field-=32*(np.sin(xx/13+yy/37)>.82)
    grain=15*np.sin(yy*1.7+xx*.6)+rng.normal(0,7,(h,w))
    ink=broad|thin
    arr=np.where(ink[...,None],base+(0.45*field+grain)[...,None], paper+field[...,None])
    return Image.fromarray(np.clip(arr,0,255).astype("uint8")),ink,thin&~broad

def sparse(seed,num):
    _,ink,_=make(seed)
    rng=np.random.default_rng(seed+1000)
    strokes=[]
    for material,mask in (("paper",~ink),("pigment",ink)):
        valid=binary_erosion(mask,structure=np.ones((3,7),bool))
        coords=np.argwhere(valid)
        for i in rng.choice(len(coords),num,replace=False):
            y,x=map(int,coords[i])
            strokes.append({"label":material,"radius":1,"points":[[x-2,y],[x+2,y]]})
    return strokes
if __name__=="__main__":
    for s in (11,23):
        make(s)[0].save(ROOT/"assets"/f"plate-{s}.png")
    with Image.open(ROOT/"assets"/"met-68421.jpg") as im:
        im.crop((8,240,472,540)).save(ROOT/"assets"/"museum-detail.png")
