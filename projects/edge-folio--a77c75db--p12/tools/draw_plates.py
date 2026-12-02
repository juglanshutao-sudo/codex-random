"""Original two-colour coastal prints, drawn from geometry. Run from project root."""
import math
import random
from PIL import Image, ImageDraw

W, H = 1200, 480
ink, teal, cream, rust = "#253f43", "#547b78", "#eed9af", "#b85539"
rng = random.Random(1812)


def wave(draw, y, x0, x1, color, phase, amp=3):
    pts = [(x, y+amp*math.sin(x/18+phase)+amp*.6*math.sin(x/7+phase))
           for x in range(x0, x1+1, 2)]
    if len(pts)>1:
        draw.line(pts, fill=color, width=2)


def make(night):
    im = Image.new("RGB", (W,H), ink if night else cream)
    d=ImageDraw.Draw(im)
    if night:
        for _ in range(130):
            x,y=rng.randrange(W),rng.randrange(210)
            d.ellipse((x,y,x+2,y+2),fill=cream)
        d.ellipse((780,34,920,174), fill=cream)
        d.ellipse((742,12,880,149), fill=ink)
    else:
        d.ellipse((315,38,511,234), fill="#cd7650")
        for y in range(40,236,7):
            dx=math.sqrt(max(0,98*98-(y-136)**2))
            d.line((413-dx,y,413+dx,y),fill="#eab58a",width=2)
        for x,y in [(90,120),(210,95),(570,138),(1040,82),(1080,91)]:
            d.line([(x-12,y),(x-4,y+2),(x,y+8),(x+5,y+2),(x+15,y-3)],fill=ink,width=2)
    horizon = 246
    far=[(x,horizon-9-13*math.sin(x/80)-7*math.cos(x/23)) for x in range(0,W+16,8)]
    d.polygon(far+[(W,H),(0,H)],fill=teal)
    d.rectangle((0,horizon+9,W,H),fill="#6d9187" if not night else "#385b60")
    for y in range(260,H,6):
        for _ in range(9):
            x=rng.randrange(-80,W)
            wave(d,y,x,x+rng.randrange(16,145),rng.choice((ink,cream,teal)),y/8,1.8+y/240)
    if not night:
        ridge=[(0,375),(75,370),(95,340),(191,319),(300,332),(365,359),(412,376),(501,382),(550,395),(620,400),(664,418),(714,424),(756,439),(900,452),(940,480)]
        d.polygon(ridge+[(0,H)],fill=ink)
        for x in range(-100,780,7):
            y0=400+55*math.sin(x/145)
            d.line((x,y0+24,x+22,y0+5),fill=teal,width=2)
        cliff=[(665,312),(690,285),(759,266),(793,245),(832,236),(883,223),(908,216),(955,210),(980,222),(1024,227),(1088,242),(1121,234),(1200,214)]
        d.polygon(cliff+[(1200,330),(1080,322),(1030,332),(920,316),(808,335),(776,323)],fill=ink)
        for x in range(760,1200,9):
            y=248+14*math.sin(x/45)
            d.line((x,y+38,x+23,y),fill=teal,width=2)
        d.polygon([(898,217),(908,110),(933,110),(946,216)],fill=cream,outline=ink,width=4)
        d.polygon([(905,162),(937,149),(940,172),(902,185)],fill=rust)
        d.rectangle((904,92,936,111),fill=ink)
        d.rectangle((910,94,916,108),fill=cream)
        d.rectangle((921,94,928,108),fill=cream)
        d.polygon([(900,92),(920,76),(940,92)],fill=ink)
        d.line((920,76,920,66),fill=ink,width=3)
        for x,y in [(390,330),(550,301)]:
            d.polygon([(x-15,y),(x+17,y),(x+9,y+6),(x-7,y+6)],fill=ink)
            d.polygon([(x-2,y-33),(x-2,y-2),(x-15,y-2)],fill=cream)
    else:
        for x,y,s in [(370,335,1),(680,275,.52),(905,315,.7)]:
            def poly(points,c):
                d.polygon([(x+a*s,y+b*s) for a,b in points],fill=c,outline=ink,width=2)
            poly([(-78,0),(72,-3),(40,16),(-46,16)],rust)
            d.line((x,y-168*s,x,y),fill=cream,width=max(2,int(4*s)))
            poly([(-6,-157),(-58,-12),(-5,-12)],cream)
            poly([(5,-137),(52,-18),(5,-29)],"#bba675")
        for y in range(370,480,9):
            wave(d,y,0,320,teal,3,4)
    # Sparse flecks impart a printed surface without an external texture.
    for _ in range(7400):
        x,y=rng.randrange(W),rng.randrange(H)
        rgb=im.getpixel((x,y))
        delta=rng.choice((-13,12))
        d.point((x,y),fill=tuple(max(0,min(255,k+delta)) for k in rgb))
    im.save("assets/"+("moon" if night else "headland")+".png",optimize=True)


if __name__=="__main__":
    make(False)
    make(True)
