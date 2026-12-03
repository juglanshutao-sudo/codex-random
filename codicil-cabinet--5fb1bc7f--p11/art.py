"""Draw native-resolution exhibit plates; Pillow is only needed to regenerate assets."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "assets"
W, H = 660, 335
S = 2
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def generate(kind):
    rng = random.Random({"watch": 914, "tide": 41, "seed": 718}[kind])
    bg, fine, ink, gold, shade = "#1e4039", "#52736a", "#ddcf9f", "#bba771", "#24463e"
    im = Image.new("RGB", (W*S, H*S), bg)
    d = ImageDraw.Draw(im)
    def line(points, color=ink, width=1):
        d.line([(int(x*S),int(y*S)) for x,y in points],fill=color,width=max(1,int(S*width)))
    def oval(x,y,a,b,color=ink,w=1,fill=None):
        d.ellipse(tuple(round(v*S) for v in (x-a,y-b,x+a,y+b)),outline=color,width=max(1,int(S*w)),fill=fill)
    def rect(x0,y0,x1,y1,color=ink,fill=None,w=1):
        d.rectangle(tuple(int(v*S) for v in (x0,y0,x1,y1)),outline=color,width=max(1,int(S*w)),fill=fill)
    def label(x,y,text,n=10,color=gold,anchor="mm"):
        font=ImageFont.truetype(font_path,int(n*S))
        d.text((x*S,y*S),text,font=font,fill=color,anchor=anchor)
    def polar(x,y,r,a):
        return x+r*math.sin(math.radians(a)), y-r*math.cos(math.radians(a))
    for x in range(8,W,26): line([(x,14),(x,H-14)],"#264a40",.5)
    for y in range(17,H,26): line([(4,y),(W-8,y)],"#264a40",.5)
    for _ in range(11500):
        x,y=rng.randrange(W*S),rng.randrange(H*S)
        d.point((x,y),fill=rng.choice(("#335247","#2c4d44","#1a3c36")))
    for x,y in [(35,35),(625,35),(35,300),(625,300)]:
        line([(x-5,y),(x+5,y)],fine);line([(x,y-5),(x,y+5)],fine)
    if kind in ("watch","tide"):
        x,y,r = 355,185,118
        if kind=="watch":
            oval(x,31,19,17,gold,3); oval(x,31,12,11,ink,1)
            rect(x-11,46,x+11,61,gold,shade)
            for j in range(-11,12,3):line([(x+j,47),(x+j,60)],gold,.9)
            rect(x-5,60,x+5,69,gold,shade)
        else:
            oval(x,48,20,18,ink,3);oval(x,48,12,11,gold)
            rect(x-7,60,x+7,73,gold,shade)
        radii=[(r+2,ink,2),(r,gold,1),(r-3,ink,.8),(r-8,gold,2),(r-11,ink,1),(r-15,ink,1),(r-19,gold,.7)]
        oval(x,y,r+1,r+1,gold,2,shade)
        for radius,col,w in radii:oval(x,y,radius,radius,col,w)
        for i in range(240):
            a=i*1.5
            line([polar(x,y,r-8,a),polar(x,y,r-3,a+.65)],gold,.65)
        for i in range(60):
            a=i*6
            line([polar(x,y,r-21,a),polar(x,y,r-(30 if i%5==0 else 25),a)],ink,1.35 if i%5==0 else .7)
        if kind=="watch":
            for i,n in enumerate("XII I II III IV V VI VII VIII IX X XI".split()):
                xx,yy=polar(x,y,r-40,i*30);label(xx,yy,n,17,ink)
            for radius in (33,36,40):oval(x,y,radius,radius,fine,.5)
            for a,rr in ((279,61),(102,84)):
                tail=polar(x,y,-15,a);left=polar(x,y,4,a-90);right=polar(x,y,4,a+90);tip=polar(x,y,rr,a)
                line([tail,left,tip,right,tail],ink,1.9);line([(x,y),tip],gold,1)
            oval(x,y,4,4,ink,1,gold)
            cx,cy=x,y+49
            oval(cx,cy,17,17,gold,1);oval(cx,cy,14,14,fine,.6)
            for i in range(12):line([polar(cx,cy,15,i*30),polar(cx,cy,11.5,i*30)],gold,.7)
            line([(cx,cy),polar(cx,cy,11,215)],ink,.8)
        else:
            for i,n in enumerate("N E S W"):
                xx,yy=polar(x,y,83,i*90);label(xx,yy,n,17,ink)
            for i in range(8):
                a=i*45
                tip=polar(x,y,72 if i%2==0 else 43,a)
                left,right=polar(x,y,11,a-90),polar(x,y,11,a+90)
                line([left,tip,right,(x,y),left],ink,1.4)
                for j in range(1,7):
                    t=j/7
                    line([(left[0]+(tip[0]-left[0])*t,left[1]+(tip[1]-left[1])*t),
                          (x+(tip[0]-x)*t,y+(tip[1]-y)*t)],gold,.65)
            oval(x,y,6,6,ink,1.5,shade)
        line([(x+r-8,y+35),(529,243),(576,243)],fine,.8)
        label(560,232,"FIG. 01" if kind=="watch" else "FIG. 02",10)
        line([(176,y-58),(214,y-58),(x-89,y-35)],fine,.7)
        label(190,y-69,"DETAIL",9)
    else:
        def pod(t):
            return (206+287*t,238-113*t-51*math.sin(math.pi*t))
        for i in range(15):
            points=[]
            for j in range(101):
                t=j/100; x,y=pod(t)
                y+=(i/14*2-1)*34*math.sin(math.pi*t)**.85
                points.append((x,y))
            line(points,ink if i in (0,7,14) else gold,1.6 if i in (0,14) else .6)
        for i in range(1,8):
            t=i/9; x,y=pod(t); rr=8+5*math.sin(math.pi*t)
            oval(x,y,rr,rr*.78,ink,.9)
        line([(487,125),(509,117),(525,96),(527,68)],ink,2)
        for x,y,dx,dy in [(474,134,-47,-71),(495,123,47,-37),(506,115,-20,-48),(215,234,-40,27)]:
            p=[]
            for k in range(31):
                t=k/30; p.append((x+dx*t+12*math.sin(math.pi*t),y+dy*t-8*math.sin(math.pi*t)))
            for k in range(30,-1,-1):
                t=k/30;p.append((x+dx*t-10*math.sin(math.pi*t),y+dy*t+9*math.sin(math.pi*t)))
            line(p,gold,1.3);line([(x,y),(x+dx,y+dy)],ink,.9)
        line([(389,173),(498,228),(560,228)],fine,.8);label(541,217,"FIG. 03",10)
    label(62,273,"1",9);label(91,273,"2",9);label(120,273,"3",9)
    line([(33,260),(120,260)],gold,1)
    for i in range(16):
        x=33+i*5.8;line([(x,260),(x,260-(8 if i%5==0 else 4))],gold,.8)
    im.resize((W,H),Image.Resampling.LANCZOS).save(OUT/(kind+".png"),optimize=True)


if __name__ == "__main__":
    for key in ("watch","tide","seed"):generate(key)
