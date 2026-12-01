"""Original procedural plates. All scene geometry and prints are drawn here."""
from math import cos, sin, pi
from pathlib import Path
import random
import sys
from PIL import Image, ImageDraw

W, H, S = 600, 360, 2


class Plate:
    def __init__(self, paper):
        self.im = Image.new('L', (W*S,H*S), paper)
        self.d = ImageDraw.Draw(self.im)

    def points(self,xy):
        return [(round(x*S),round(y*S)) for x,y in xy]

    def line(self,xy,ink,width=1):
        self.d.line(self.points(xy),fill=ink,width=max(1,round(width*S)),joint='curve')

    def poly(self,xy,ink):
        self.d.polygon(self.points(xy),fill=ink)

    def disc(self,x,y,rx,ry,ink):
        self.d.ellipse(self.points([(x-rx,y-ry),(x+rx,y+ry)]),fill=ink)

    def save(self,path):
        self.im.resize((W,H),Image.Resampling.LANCZOS).save(path)


def tide():
    p=Plate(232)
    p.disc(429,88,50,50,192)
    for y in range(46,136,5):
        dx=(50**2-(88-y)**2)**.5
        p.line([(429-dx,y),(429+dx,y)],214,.8)
    p.poly([(0,194),(0,170),(68,153),(111,157),(158,141),(180,139),(202,151),
            (254,130),(282,129),(308,142),(337,145),(405,130),(433,136),
            (486,121),(530,132),(570,125),(600,118),(600,194)],172)
    p.poly([(0,190),(0,169),(56,166),(102,172),(150,158),(235,161),
            (304,152),(367,160),(417,145),(500,158),(549,153),(600,155),(600,193)],119)
    p.poly([(0,181),(600,177),(600,360),(0,360)],206)
    rng=random.Random(718)
    for _ in range(550):
        y=rng.uniform(182,365)
        x=rng.uniform(-18,615)
        p.line([(x,y),(x+rng.uniform(3,8+(y-180)*.16),y+rng.uniform(-1,.5))],
               rng.choice([145,162,178,224]),rng.uniform(.5,1.3))
    # The pier zigzags from the foreground to a small signal lantern.
    p.poly([(60,360),(179,360),(330,238),(285,237)],45)
    p.poly([(285,237),(330,238),(269,205),(248,206)],65)
    p.poly([(248,206),(269,205),(353,187),(346,187)],48)
    for k in range(22):
        t=k/22
        y=360-122*t
        l=60+225*t
        r=179+151*t
        p.line([(l,y),(r,y+1)],144,1.7-.8*t)
    for x,y,h in [(72,351,42),(128,319,36),(184,290,31),(233,262,23),(282,238,17),
                  (319,236,18),(271,209,13),(349,188,20)]:
        p.line([(x,y+4),(x,y-h)],35,3 if h>20 else 2)
    p.line([(72,309),(128,283),(184,259),(233,239),(282,221)],55,2)
    p.disc(349,165,2.7,3.7,36)
    for x,y,size in [(130,84,14),(164,92,9),(365,116,6)]:
        p.line([(x-size,y),(x-5,y-2),(x,y+3),(x+5,y-2),(x+size,y)],73,1.8)
    return p


def ebb():
    p=Plate(224)
    rng=random.Random(1007)
    # Contour lines interrupted by tidal pools; the main channel and its
    # side creeks form a fishbone at the locus occupied by the high-tide pier.
    for band in range(-21,53):
        pts=[]
        for x in range(-4,607,4):
            y=band*11+23*sin(x/72+band*.05)+8*cos(x/23+band*.09)-x*.17
            pts.append((x,y))
        p.line(pts,178 if band%3 else 149,1 if band%3 else 1.8)
    for _ in range(55):
        x,y=rng.randint(0,600),rng.randint(0,360)
        rx=rng.uniform(2,13)
        p.disc(x,y,rx,rx*.23,154)
    trunk=[(130+1.02*t+10*sin(t/23),375-t) for t in range(0,402,3)]
    for n in range(1,15):
        k=n*8
        x,y=trunk[k]
        reach=67*(1-k/200)
        for sign in (-1,1):
            pts=[(x+sign*reach*s/12+4*sin(s/2),y-2.6*s-2*sin(s/4)) for s in range(13)]
            p.line(pts,242,7)
            p.line(pts,90,3.3)
            p.line(pts,139,1)
    p.line(trunk,247,19)
    p.line(trunk,74,13)
    p.line([(x+2,y) for x,y in trunk],119,4)
    # An original stylised curlew in a smooth shallow patch.
    p.disc(135,117,48,13,221)
    p.poly([(98,104),(116,107),(127,103),(141,100),(148,94),(148,90),
            (154,88),(158,90),(158,94),(154,96),(150,109),(143,115),
            (127,118),(115,114)],49)
    p.line([(157,92),(172,93),(180,98),(184,104)],49,2.3)
    p.line([(130,115),(128,127),(123,131)],49,1.6)
    p.line([(138,114),(139,124),(145,129)],49,1.6)
    return p


def rain():
    p=Plate(211)
    p.disc(431,88,31,31,245)
    rng=random.Random(421)
    for row,(base,ink) in enumerate([(192,166),(237,127),(288,98)]):
        x=-18
        while x<620:
            w=rng.randint(14,48)
            h=rng.randint(14,66)
            p.poly([(x,base+50),(x,base-h),(x+w,base-h),(x+w,base+50)],ink)
            for win_y in range(base-h+7,base,10):
                for win_x in range(x+5,x+w-4,9):
                    if rng.random()<.5:
                        p.line([(win_x,win_y),(win_x+2,win_y)],ink+33,2)
            x+=w+rng.randint(1,4)
    for _ in range(111):
        x,y=rng.randint(-10,620),rng.randint(-10,370)
        length=rng.uniform(3,23)
        p.line([(x,y),(x-length*.22,y+length)],233,1.3)
        p.disc(x-length*.22,y+length,1.1,1.6,218)
    for x in [27,313,570]:
        p.poly([(x-4,0),(x+6,0),(x+6,360),(x-4,360)],59)
        p.line([(x+7,0),(x+7,360)],221,2)
    p.poly([(0,290),(600,290),(600,307),(0,312)],62)
    return p


def tea():
    p=Plate(226)
    for y in range(28,324,4):
        p.line([(35,y),(565,y)],218,.6)
    p.disc(320,277,152,22,174)
    p.disc(312,272,158,18,92)
    p.disc(311,267,159,18,207)
    p.disc(318,268,133,10,177)
    p.disc(422,202,43,36,72)
    p.disc(425,200,30,23,226)
    p.poly([(178,166),(420,166),(413,204),(400,234),(379,253),(359,261),
            (240,261),(219,250),(197,225),(186,200)],80)
    p.disc(299,165,122,23,105)
    p.disc(300,164,114,17,222)
    p.disc(300,168,100,11,69)
    for i in range(18):
        x=202+i*11
        y=193+7*cos(i*.31)
        p.line([(x,y),(x+4,y+13),(x+8,y+1)],141,1.6)
    for k in range(6):
        pts=[]
        for i in range(102):
            t=i/101
            x=269+k*10+sin(t*7+k*.11)*(10+24*t)+12*t
            y=146-105*t+k*sin(t*3)*.4
            pts.append((x,y))
        p.line(pts,103+15*k,1.6)
    return p


if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=False)
    for name, painter in [('high',tide),('low',ebb),('outside',rain),('inside',tea)]:
        painter().save(out/f'{name}.png')
