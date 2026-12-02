"""Original vector plates. Coordinates in PDF points, measured from the upper left."""
from math import cos, sin, pi
from random import Random
import pymupdf as f

DARK=(.10,.17,.18)
BLUE=(.15,.33,.39)
FAINT=(.65,.72,.71)
PALE=(.88,.90,.88)
RUST=(.67,.20,.12)
BRASS=(.83,.73,.51)
WHITE=(1,1,1)
W=841.88976/2
H=595.2756

def line(p, *pts, c=DARK, w=1):
    p.draw_polyline(pts, color=c, width=w, closePath=False, lineCap=1, lineJoin=1)

def poly(p, pts, fill=None, stroke=DARK, w=1):
    p.draw_polyline(pts, color=stroke, fill=fill, width=w, closePath=True, lineJoin=1)

def box(p,x,y,r,b,fill=None,stroke=None,w=.8):
    p.draw_rect((x,y,r,b),fill=fill,color=stroke,width=w)

def oval(p,x,y,r,b,fill=None,stroke=DARK,w=1):
    p.draw_oval((x,y,r,b),color=stroke,fill=fill,width=w)

def curve(p, a,b,c,d, ink=RUST, w=2):
    p.draw_bezier(a,b,c,d,color=ink,width=w,closePath=False,lineCap=1)

def dots(p,x,y,x2,y2,step,random):
    sh=p.new_shape()
    for xx in range(int(x),int(x2),step):
        for yy in range(int(y),int(y2),step):
            if random.random()<.82:
                xx1=xx+random.uniform(-1,1)
                sh.draw_line((xx1,yy),(xx1+.15+random.random(),yy))
    sh.finish(color=FAINT,width=.42,closePath=False);sh.commit()

def bench(p,x,y,s=1, ink=FAINT):
    def pt(a,b): return x+a*s,y+b*s
    def shape(pts, fill):
        poly(p,[pt(*a) for a in pts],fill,ink,.8)
    shape([(0,0),(202,0),(215,-6),(16,-6)],WHITE)
    shape([(0,0),(202,0),(202,5),(0,5)],PALE)
    for a in (15,160):
        shape([(a,5),(a+6,5),(a+5,29),(a+1,29)],PALE)
    for i in range(4):
        dx=12+49*i
        shape([(dx,-12),(dx+40,-12),(dx+43,-36),(dx+3,-36)],WHITE)
        line(p,pt(dx+5,-11),pt(dx+5,-4),c=ink,w=.7)

def medal(p,x,y,s,txt,front=True):
    def pt(a,b):return x+a*s,y+b*s
    verts=[(-42,-53),(28,-57),(42,-45),(46,35),(37,48),(-33,55),(-45,46),(-49,-42)]
    poly(p,[pt(a+2,b+3) for a,b in verts],DARK,None)
    poly(p,[pt(a,b) for a,b in verts],BRASS,DARK,1.2*s)
    oval(p,*pt(-12,-45),*pt(-2,-35),WHITE,DARK,.9*s)
    rng=Random(439)
    for i in range(112):
        a,b=rng.uniform(-39,33),rng.uniform(-38,41)
        if abs(a)<29 and -24<b<23 and front:continue
        line(p,pt(a,b),pt(a+rng.uniform(1,4),b-rng.uniform(.2,1.1)),c=(.62,.52,.35),w=.35*s)
    if front:txt(p,*pt(-33,24),"39",43*s,"serif",DARK)
    else:
        for dy in (0,3,7):line(p,pt(18,45+dy/3),pt(35,42+dy/4),c=BLUE,w=1.2*s)
    return pt(-7,-40)

def mug(p,x,y,s,mark=True):
    def pt(a,b):return x+a*s,y+b*s
    oval(p,*pt(25,-26),*pt(67,12),WHITE,BLUE,2*s)
    oval(p,*pt(33,-19),*pt(57,5),WHITE,BLUE,1*s)
    poly(p,[pt(-41,-28),pt(40,-28),pt(33,33),pt(20,37),pt(-24,36),pt(-35,31)],WHITE,BLUE,2*s)
    oval(p,*pt(-42,-34),*pt(41,-21),WHITE,BLUE,2*s)
    for dy in (-17,-13,23):
        curve(p,pt(-37,dy),pt(-12,dy+5),pt(14,dy+5),pt(38 if dy<0 else 32,dy+1),BLUE,.8*s)
    if mark:
        poly(p,[pt(23,-25),pt(26,-20),pt(35,-22),pt(39,-28),pt(34,-26)],DARK,None)
    for i in range(7):line(p,pt(-28+i*2,-7),pt(-24+i*1.8,16),c=FAINT,w=.5*s)

def hand(p,x,y,s):
    def pts(q):return [(x+a*s,y+b*s) for a,b in q]
    edge=[(-76,27),(-58,12),(-43,6),(-28,4),(-4,-6),(11,-20),(16,-20),(17,-15),(8,-4),(34,-15),(40,-15),(41,-11),(26,-2),(47,-9),(51,-8),(51,-5),(32,6),(44,2),(49,3),(49,6),(25,18),(3,29),(-13,36),(-29,37),(-53,55)]
    poly(p,pts(edge),WHITE,DARK,1.4)
    for q in [[(-39,13),(-18,13),(-7,9)], [(-18,28),(-11,24),(-10,17)],[(11,3),(17,1)],[(15,12),(25,7)]]:
        line(p,*pts(q),c=FAINT,w=.8)
    for i in range(8):
        line(p,*pts([(-52+i*1.1,24+i*1.6),(-66+i*.7,35+i*1.5)]),c=FAINT,w=.55)

def frame(p,x=47,y=160,w=314,h=132):
    box(p,x,y,x+w,y+h,PALE)
    for i in range(6):
        yy=y+15+i*19
        line(p,(x,yy),(x+w,yy),c=WHITE,w=1)
        for j in range(4):
            xx=x+(i%2*36)+j*78
            if xx < x+w:line(p,(xx,yy),(xx,min(y+h,yy+18)),c=WHITE,w=1)
    box(p,x+w*.54,y+10,x+w*.89,y+h*.65,WHITE,BLUE,1.1)
    line(p,(x+w*.57,y+h*.62),(x+w*.86,y+h*.62),c=BLUE,w=.8)
    box(p,x+w*.51,y+h*.65,x+w*.92,y+h*.68,BLUE)

def plate(p,art,txt):
    rng=Random(389+sum(ord(c) for c in art))
    def label(x,y,t):txt(p,x,y,t,8,"sans",BLUE)
    if art in ("coverN","coverD"):
        frame(p,40,246,340,158);bench(p,65,415,1.05,BLUE)
        if art=="coverN":
            a=medal(p,288,331,.35,txt)
            curve(p,a,(280,281),(304,295),(301,268),RUST,1.6)
        else:
            curve(p,(294,356),(290,386),(331,424),(314,439),RUST,2)
            curve(p,(314,439),(298,449),(290,427),(297,404),RUST,2)
        return
    if art in ("inside","outside"):
        y=H/2
        dots(p,52,169,353,309,6,rng)
        box(p,293,y-59,309,y-5,PALE,BLUE);box(p,293,y+5,309,y+63,PALE,BLUE)
        if art=="inside":
            mug(p,124,y-6,.96)
            a=medal(p,194,y-13,.45,txt)
            curve(p,a,(209,y-49),(241,y-57),(253,y-12),RUST,2.4)
            curve(p,(253,y-12),(255,y-4),(259,y),(273,y),RUST,2.4)
            oval(p,247,y-14,256,y-5,WHITE,DARK,1)
            for ax,ay,bx,by in [(165,y-38,171,y-45),(158,y-40,158,y-48)]:
                line(p,(ax,ay),(bx,by),c=DARK,w=1.4)
        else:
            hand(p,134,y+1,.98)
            curve(p,(274,y),(229,y-1),(206,y-11),(177,y-16),RUST,2.4)
            curve(p,(177,y-16),(144,y-58),(108,y-28),(137,y-10),RUST,2.4)
            curve(p,(137,y-10),(147,y-5),(161,y-6),(177,y-16),RUST,2.4)
        line(p,(273,y),(W+.1,y),c=RUST,w=2.4)
        return
    # The horizontal seat section recurs behind each material study.
    dots(p,56,151,352,294,6,rng)
    line(p,(32,300),(389,300),c=FAINT,w=.65)
    bench(p,49,294,.42)
    if art=="token":
        a=medal(p,222,226,1.24,txt)
        curve(p,a,(201,171),(199,153),(187,149),RUST,2.3)
        curve(p,a,(204,171),(200,163),(185,159),RUST,1.25)
    elif art=="mug":
        mug(p,211,227,1.35)
        oval(p,279,204,286,211,DARK,DARK)
        line(p,(281,206),(294,193),c=DARK,w=1.1)
    elif art=="slot":
        box(p,71,193,342,215,PALE,BLUE);box(p,71,236,342,257,PALE,BLUE)
        for xx in range(80,330,8):
            line(p,(xx,253),(xx+6,240),c=FAINT,w=.6)
        for i in range(3):curve(p,(85,227+i*2),(146,207+i*2),(199,249),(312,216+i*2),BLUE,.65)
        curve(p,(53,244),(118,242),(139,224),(192,228),RUST,1.9)
    elif art in ("ledger","note"):
        poly(p,[(102,179),(291,174),(309,264),(288,278),(121,282)],WHITE,BLUE)
        for yy in range(194,265,16):line(p,(112,yy),(294,yy-5),c=FAINT,w=.65)
        if art=="ledger":
            txt(p,139,239,"请挂回",28,"serif",DARK)
            for i in range(6):
                curve(p,(241-i*1.2,257+i),(244,242-i*1.5),(262+i,247-i),(264+i,256),RUST,.55)
            curve(p,(342,262),(315,241),(311,231),(282,229),RUST,2)
        else:
            for xx in (158,212,258):line(p,(xx,182),(xx+11,274),c=FAINT,w=.7)
            txt(p,125,210,"交接",12,"sans",BLUE)
            curve(p,(183,245),(172,222),(228,237),(252,246),DARK,1.4)
            line(p,(183,245),(246,251),c=DARK)
            curve(p,(245,250),(274,258),(281,286),(334,280),RUST,2)
    elif art=="loop":
        bench(p,69,252,.89,BLUE)
        curve(p,(277,153),(265,181),(281,221),(257,238),RUST,2.8)
        curve(p,(257,238),(259,275),(213,290),(221,260),RUST,2.8)
        curve(p,(221,260),(225,243),(245,238),(257,238),RUST,2.8)
        for x,y,s in [(292,274,4),(303,284,3),(316,290,2)]:oval(p,x,y,x+2*s,y+s,BLUE,None)
    elif art=="wear":
        poly(p,[(66,204),(331,195),(334,230),(70,244)],WHITE,BLUE,1.3)
        for dy in range(3):
            line(p,(70,215+dy*2),(179,210+dy*2),(190,211+dy*2),c=BLUE,w=1)
            line(p,(234,208+dy*2),(329,204+dy*2),c=BLUE,w=1)
        poly(p,[(177,210),(185,215),(201,221),(222,218),(237,206),(227,207),(208,211)],DARK,None)
        for i in range(18):
            x=183+i*2
            line(p,(x,218+rng.uniform(-1,3)),(x+2,225+rng.uniform(-2,2)),c=FAINT,w=.6)
        mug(p,96,267,.3)
    elif art=="back":
        medal(p,216,227,1.22,txt,False)
        for i in range(3):
            line(p,(269,258+i*3),(306,258+i*3),c=BLUE,w=.8+i*.25)
