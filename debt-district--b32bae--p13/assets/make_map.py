"""Draw an original isometric port in a restricted dusk palette. No downloaded art."""
from PIL import Image, ImageDraw
import random
from pathlib import Path
S = 2
W, H = 480, 240
def generate():
    rng=random.Random(1409)
    img=Image.new("RGB",(W,H),"#203b44")
    d=ImageDraw.Draw(img)
    def iso(u,v,z=0):
        return (int(232+(u-v)*15),int(-72+(u+v)*7.5-z))
    def tile(u,v,du,dv,fill,z=0,outline=None):
        d.polygon([iso(u,v,z),iso(u+du,v,z),iso(u+du,v+dv,z),iso(u,v+dv,z)], fill,outline)
    def box(u,v,du,dv,z,h,top,l,r):
        a,b,c,e=[iso(x,y,z) for x,y in [(u,v),(u+du,v),(u+du,v+dv),(u,v+dv)]]
        aa,bb,cc,ee=[(x,y-h) for x,y in (a,b,c,e)]
        d.polygon([e,c,cc,ee],l)
        d.polygon([c,b,bb,cc],r)
        d.polygon([aa,bb,cc,ee],top)
        return aa,bb,cc,ee
    for _ in range(1900):
        x,y=rng.randrange(W),rng.randrange(H)
        d.line((x,y,x+rng.randrange(1,7),y),rng.choice(["#264650","#294a52","#33565b","#213f48"]))
    ground=["#56675c","#53655a","#586a60","#506158"]
    walls=[("#96a48d","#62786f","#435e59"),("#bd9e83","#886f61","#695d54"),("#9ca7a0","#698185","#536c72"),("#ba8870","#956950","#765849"),("#899890","#5a706d","#485e61")]
    for s in range(-10,56):
        for u in range(-10,35):
            v=s-u
            if not -8<v<30:continue
            # A wide shipping channel and a narrow inlet between stone quays.
            if v in (12,13,14) or (u>=21 and v>=15): continue
            tile(u,v,1,1,rng.choice(ground))
            road=(u%5==0 or v%5==0)
            if road:
                tile(u,v,1,1,"#425951")
                if u%5==0 and v%5:tile(u+.47,v+.2,.05,.28,"#889183")
                if v%5==0 and u%5:tile(u+.2,v+.47,.28,.05,"#889183")
            else:
                tile(u+.08,v+.08,.84,.84,"#687769")
            if v==11:
                a,b=iso(u,v+1),iso(u+1,v+1)
                d.line([a,b],"#b49c7a",width=2)
                d.line([(a[0],a[1]+2),(b[0],b[1]+2)],"#484e48",width=2)
            if v==15:d.line([iso(u,v),iso(u+1,v)],"#b7a888",width=2)
    items=[]
    for u in range(-6,30):
        for v in range(-5,28):
            if v in (12,13,14) or (u>=21 and v>=15) or u%5==0 or v%5==0: continue
            if v==11:continue
            if u%5 in (1,3) and v%5 in (1,3):
                items.append((u,v))
    for u,v in sorted(items,key=lambda p:sum(p)):
        if rng.random()<.24:
            for i in range(rng.randrange(2,5)):
                x,y=iso(u+rng.random()*1.2,v+rng.random()*1.2)
                d.rectangle((x-1,y-6,x,y),"#685a4e")
                d.ellipse((x-4,y-12,x+3,y-4),"#324f49")
                d.ellipse((x-4,y-13,x+1,y-8),"#78917a")
            continue
        du,dv=rng.choice([1.0,1.25,1.6]),rng.choice([1.0,1.35,1.55])
        h=rng.choice([8,10,12,14,17,22])
        top,l,r=rng.choice(walls)
        a,b,c,e=box(u+.16,v+.14,du,dv,0,h,top,l,r)
        for floor in range(4,h-1,5):
            for i in range(2, int(du*13),5):
                x=e[0]+i;y=e[1]+i*.5+floor
                d.line((int(x),int(y),int(x),int(y+2)),rng.choice(["#eac098","#3c5650","#6c7362"]))
            for i in range(2, int(dv*13),5):
                x=c[0]+i;y=c[1]-i*.5+floor
                d.line((int(x),int(y),int(x),int(y+2)),rng.choice(["#b1a888","#3a504f","#5e6a60"]))
        d.line([e,c,b],"#d1b99a")
        if rng.random()<.5:
            box(u+.38,v+.32,.45,.45,h,3,top,l,r)
        if rng.random()<.18:
            x,y=iso(u+.4,v+.4,h)
            d.line((x,y,x,y-6),"#414e4d");d.line((x-2,y-5,x+3,y-5),"#7c8981")
    for u in (0,10,20):
        tile(u-.05,11.72,.9,3.55,"#a78b72",2)
        tile(u+.06,11.72,.66,3.55,"#526260",2)
        for v in [12,13,14,15]:
            x,y=iso(u,v,2);d.line((x,y-3,x,y),"#b1a38b")
        d.line([iso(u,11.8,5),iso(u,15,5)],"#b7ac93")
    for u,v in [(8,13),(16,13.8),(26,12.5)]:
        tile(u,v,1.3,.45,"#a77557")
        tile(u+.2,v+.02,.85,.32,"#b9a98d",2)
        box(u+.3,v+.1,.27,.23,2,3,"#d2bc9b","#99846f","#7d7464")
    img.resize((W*S,H*S),Image.Resampling.NEAREST).save(Path(__file__).with_name("harbor.png"),optimize=True)
if __name__=="__main__":generate()
