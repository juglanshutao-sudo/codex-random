"""Rebuild the three original 1000×600 colour-block prints, including cut and brush marks."""
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
W, H = 1000, 600
INK = "#193d44"
CREAM = "#f4dfaa"
RUST = "#bc5138"
GOLD = "#e8ad57"


class Print:
    def __init__(self, seed, paper):
        self.rng = random.Random(seed)
        self.seed = seed
        self.image = Image.new("RGB", (W,H), paper)
        self.draw = ImageDraw.Draw(self.image)
        self.subject = Image.new("1", (W,H), 0)
        self.subject_draw = ImageDraw.Draw(self.subject)
        self.tracking = 0

    def shape(self, pts, color, rough=1.7):
        # Small, irregular knife marks along the edge of each painted paper.
        contour = []
        for a,b in zip(pts,pts[1:] + pts[:1]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = math.hypot(dx,dy)
            steps = max(1, round(length/6))
            for i in range(steps):
                n = self.rng.uniform(-rough, rough) if i else 0
                t=i/steps
                contour.append((a[0]+dx*t-n*dy/max(1,length), a[1]+dy*t+n*dx/max(1,length)))
        self.draw.polygon(contour, fill=color)
        self.subject_draw.polygon(contour, fill=self.tracking)

    def stroke(self, pts, color, width):
        self.draw.line(pts, fill=color, width=width, joint="curve")
        self.subject_draw.line(pts, fill=self.tracking, width=width, joint="curve")

    def disc(self, x,y,r,color):
        self.shape([(x+r*math.cos(t/55*math.tau),y+r*math.sin(t/55*math.tau)) for t in range(55)],color,.5)

    def waves(self, y0, colors, qty):
        for _ in range(qty):
            y=self.rng.randint(y0,H)
            x=self.rng.randint(-40,W)
            n=self.rng.uniform(3,21)*(0.8+(y-y0)/210)
            self.shape([(x,y),(x+n*.55,y-1),(x+n,y+1),(x+n*.36,y+2.7)],self.rng.choice(colors),.25)

    def hills(self, points, color):
        self.shape(points+[(W,H),(0,H)],color)

    def bird(self,x,y,s,color):
        self.shape([(x-15*s,y-3*s),(x-5*s,y),(x,y+5*s),(x+6*s,y-2*s),(x+16*s,y-4*s),(x+6*s,y+1*s),(x,y+9*s),(x-6*s,y+3*s)],color,.25)

    def ink(self):
        # Coarse directional inking, short pigment voids and a final tooth at pixel scale.
        raw=np.asarray(self.image).astype(float)
        rng=np.random.default_rng(self.seed)
        blot=Image.fromarray(np.clip(127+rng.normal(0,22,(38,55)),0,255).astype('uint8')).resize((W,H),Image.Resampling.BICUBIC)
        field=(np.asarray(blot).astype(float)-127)*.29+rng.normal(0,4.7,(H,W))
        gaps=rng.random((H,W)) < .023
        raw+=field[:,:,None]
        raw[gaps]=raw[gaps]*.80+np.array([239,214,165])*.20
        return Image.fromarray(np.uint8(np.clip(raw,0,255)))


def ferry(p,x,y,s,palette):
    deck, cabin, accents, windows=palette
    def shape(pts,color):
        p.shape([(x+a*s,y+b*s) for a,b in pts],color,.75*s)
    shape([(-146,0),(130,-2),(158,-12),(142,10),(105,26),(-96,28),(-132,17)],deck)
    shape([(-138,2),(125,1),(147,-6),(139,2),(112,8),(-125,12)],accents)
    shape([(-97,-4),(-86,-31),(74,-33),(102,-6)],cabin)
    shape([(-91,-32),(71,-37),(82,-31),(-91,-25)],deck)
    for n in range(8):
        a=-76+n*19
        shape([(a,-23),(a+11,-23),(a+13,-9),(a-1,-9)],windows)
    shape([(-18,-35),(-13,-60),(3,-60),(1,-34)],deck)
    shape([(-14,-58),(3,-58),(2,-51),(-14,-50)],accents)
    p.stroke([(x+45*s,y-33*s),(x+46*s,y-78*s)],deck,max(1,round(2*s)))
    shape([(46,-77),(68,-71),(46,-65)],accents)


def stamp(p,x,y,ink):
    # In-world ferry cancellation: an abstract double ring and a moving current.
    for r in (37,32):
        p.draw.ellipse((x-r,y-r,x+r,y+r),outline=ink,width=2)
        p.subject_draw.ellipse((x-r,y-r,x+r,y+r),outline=p.tracking,width=2)
    for i in range(3):
        pts=[(x-49+k*4,y-4+7*i+math.sin(k/3)*2.8) for k in range(27)]
        p.stroke(pts,ink,1)
    p.shape([(x-16,y-14),(x+12,y-14),(x+6,y-10),(x-11,y-10)],ink,.15)
    p.shape([(x-3,y-23),(x+3,y-23),(x+3,y-16),(x-3,y-16)],ink,.15)


def departure():
    p=Print(18,"#e8cea0")
    p.disc(665,140,89,"#db794c")
    for x,y,n in [(36,87,197),(68,98,123),(423,72,92),(821,167,141),(580,145,139)]:
        p.shape([(x,y),(x+n*.6,y-3),(x+n,y),(x+n*.48,y+4)],"#f1dbad",.6)
    p.hills([(0,192),(56,176),(119,195),(192,172),(233,174),(311,148),(338,146),(411,181),(465,183),(546,218),(626,209),(701,232),(779,215),(844,186),(912,179),(1000,147)],"#8caba1")
    p.hills([(0,229),(107,215),(172,240),(248,218),(326,209),(402,235),(492,250),(558,267),(627,264),(716,250),(788,239),(865,206),(912,199),(1000,180)],"#648d86")
    p.hills([(0,272),(105,262),(177,278),(249,260),(351,252),(431,271),(528,281),(639,275),(718,283),(842,244),(944,212),(1000,216)],"#395f61")
    p.shape([(0,282),(1000,274),(1000,H),(0,H)],"#90afa0")
    p.waves(284,["#588a85","#b8c3a1","#d3ca9f"],495)
    for i in range(35):
        y=p.rng.randrange(292,490); x=p.rng.gauss(652,28+(y-290)*.13)
        p.shape([(x,y),(x+22,y-1),(x+10,y+2)],"#e4c991",.3)
    # Ferry rope overlaps an iron mooring ring on the near pier.
    p.tracking = 1
    ferry(p,540,385,1.16,(INK,"#e5cd97",RUST,"#43666a"))
    p.tracking = 0
    p.stroke([(382,391),(313,421),(230,442),(133,452)],INK,3)
    p.stroke([(382,389),(310,419),(230,440),(133,450)],"#dfbe86",1)
    p.shape([(0,375),(88,394),(313,490),(263,506),(0,443)],"#dd9768")
    p.shape([(0,413),(267,492),(266,507),(0,448)],INK)
    for x,y in [(18,423),(96,453),(211,489)]: p.shape([(x,y),(x+13,y+4),(x+10,620),(x-7,615)],"#364e4c")
    p.shape([(89,401),(91,352),(108,349),(113,408)],INK)
    p.disc(101,354,11,"#bc6c45")
    for x,y,s in [(262,104,.75),(304,110,.59),(776,83,.9),(810,67,.43)]: p.bird(x,y,s,INK)
    stamp(p,898,78,"#aa7654")
    return p


def missed():
    p=Print(35,"#d8bda1")
    p.hills([(0,250),(105,217),(197,227),(290,196),(361,218),(469,214),(578,254),(693,203),(776,216),(879,190),(942,191),(1000,164)],"#a2a49e")
    p.hills([(0,285),(112,255),(197,279),(304,250),(406,273),(503,245),(628,273),(760,253),(864,220),(1000,238)],"#738b88")
    p.shape([(0,285),(1000,280),(1000,H),(0,H)],"#93a19a")
    p.waves(283,["#d0bca1","#738c87","#6a8987"],475)
    # The ferry has gone; the waiting shelter frames a vast unoccupied berth.
    p.shape([(0,446),(240,425),(548,450),(702,536),(565,601),(0,601)],"#ac7658")
    for i in range(14):
        x=-150+i*67;p.stroke([(x,600),(x+218,441)],"#805c4f",2)
    for x,ht in [(77,285),(438,239)]:
        p.shape([(x,ht),(x+13,ht-5),(x+15,466),(x-1,471)],INK)
    p.shape([(18,270),(242,161),(487,217),(504,239),(233,196),(41,292)],"#994d3e")
    p.shape([(42,283),(242,187),(498,231),(486,248),(250,208),(46,302)],INK)
    for i in range(16):
        x=i*14
        p.stroke([(238+x,169+x*.20),(239+x,184+x*.20)],"#c77e61",2)
    p.stroke([(365,232),(365,270)],INK,3)
    p.disc(365,278,23,INK);p.disc(365,278,18,"#e2c9a0")
    p.stroke([(365,264),(365,278),(375,280)],INK,2)
    p.shape([(158,386),(332,390),(358,400),(153,399)],"#954836")
    for x in [165,331]:p.shape([(x,399),(x+7,399),(x+8,436),(x-1,436)],INK)
    p.tracking = 1
    p.shape([(216,381),(241,379),(251,387),(225,389)],CREAM)
    p.stroke([(221,382),(232,385),(241,381)],"#a47655",1)
    p.tracking = 0
    p.shape([(721,306),(741,306),(735,313),(723,313)],INK)
    for _ in range(172):
        x=p.rng.randrange(W);y=p.rng.randrange(H)
        p.stroke([(x,y),(x-4,y+8)],"#9c9e97",1)
    stamp(p,900,82,"#967761")
    return p


def home():
    p=Print(53,"#344e63")
    p.disc(211,133,43,"#dfbf81")
    p.disc(231,119,43,"#344e63")
    for _ in range(56):
        p.disc(p.rng.randrange(W),p.rng.randrange(12,190),p.rng.choice([1,1,2]),"#bea98a")
    p.hills([(0,205),(103,172),(180,196),(268,178),(359,209),(401,198),(508,232),(612,200),(701,215),(791,183),(872,204),(1000,152)],"#51606d")
    p.hills([(0,262),(115,241),(229,259),(339,232),(459,256),(569,248),(688,233),(790,251),(908,206),(1000,222)],"#253f50")
    p.shape([(0,278),(1000,265),(1000,H),(0,H)],"#456d72")
    p.waves(280,["#738c87","#254e5c","#83918a"],580)
    p.shape([(1000,222),(898,247),(800,289),(740,321),(685,331),(708,342),(815,318),(911,303),(1000,285)],"#182f3f")
    p.tracking = 1
    p.shape([(726,303),(745,209),(756,209),(767,292)],"#cbb58d")
    p.shape([(741,217),(743,196),(758,195),(761,216)],"#dda755")
    p.shape([(736,196),(749,184),(763,194),(763,198)],"#182f3f")
    p.tracking = 0
    p.shape([(745,201),(402,180),(231,187),(745,212)],"#9b9c83")
    for i in range(4):
        x=800+i*40; y=259-i*13
        p.shape([(x,y),(x+3,y-27),(x+22,y-29),(x+31,y-17),(x+32,y+1)],"#32434b")
        p.shape([(x,y-23),(x+14,y-38),(x+32,y-24),(x+33,y-19)],"#9c5e48")
        p.shape([(x+11,y-16),(x+17,y-17),(x+17,y-9),(x+11,y-8)],GOLD)
    for _ in range(113):
        y=p.rng.randrange(319,593);x=p.rng.gauss(747,7+(y-318)*.14)
        p.shape([(x,y),(x+p.rng.randint(5,28),y),(x+4,y+2)],p.rng.choice([GOLD,"#9d9f7b","#818f79"]),.12)
    ferry(p,427,410,.94,("#142e40","#b88c69","#bd6d4d","#e4b15e"))
    p.shape([(0,488),(83,503),(133,530),(259,551),(374,600),(0,600)],"#1d3642")
    for x in [31,64,120,169,184,224]:
        y=496+x*.30
        p.stroke([(x,y+8),(x+3,y-41)],"#273e46",3)
    stamp(p,899,77,"#849187")
    return p


if __name__=="__main__":
    for key,create in [('departure',departure),('missed',missed),('home',home)]:
        plate=create()
        plate.subject.save(BASE/'plates'/f'{key}-subject.png',optimize=True)
        image=plate.ink()
        image.save(BASE/'plates'/f'{key}.png',optimize=True)
