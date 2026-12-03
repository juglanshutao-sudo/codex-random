"""Original artwork in millimetres, drawn as vector paths for each printed leaf."""
import math
import random
from html import escape

INK = "#202f39"
CREAM = "#fff6da"
RED = "#c04631"
PALE = "#f7f1e4"
SERIF = "Noto Serif CJK SC"
SANS = "Noto Sans CJK SC"
MONO = "DejaVu Sans Mono"
W, H, A, M, B = 297, 210, 90, 148.5, 207
STORIES = [
    ("隔窗", "WINDOW LIGHT", "17.42", "我看见", "车窗里一排倒影，最后才认出", "你。"),
    ("递信", "PAPER IN FLIGHT", "17.49", "你递来", "一张旧车票。我把它叠成", "一只鸟。"),
    ("避雨", "UNDER ONE ROOF", "18.03", "我们共用", "一个站名，却从没共用", "一把伞。"),
]


class Drawing:
    def __init__(self):
        self.parts = []
    def add(self, code):
        self.parts.append(code)
    def path(self, d, fill="none", stroke="none", width=.35, extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')
    def box(self, x, y, w, h, color, radius=0):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')
    def circle(self, x, y, r, color):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
    def line(self, x, y, u, v, color, width=.35):
        self.path(f"M{x},{y} L{u},{v}", stroke=color, width=width)
    def txt(self, x, y, value, size, color=INK, family=SANS, anchor="start", weight="normal", spacing=0):
        self.add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}" letter-spacing="{spacing}">{escape(value)}</text>')
    def start(self, attr):
        self.add(f"<g {attr}>")
    def end(self):
        self.add("</g>")


def skyline(d, col):
    for base in (-144, -27, 90, 207):
        d.start(f'transform="translate({base} 0)"')
        d.path("M0 103 V92 H8 V89 H11 V94 H17 V84 H24 V80 H26 V84 H31 V95 H36 V91 H47 V86 H49 V83 H56 V90 H64 V85 H72 V88 H78 V79 H81 V77 H82 V79 H89 V92 H96 V87 H111 V93 H117 V105 Z", col)
        for x in (19,22,27,39,53,66,70,79,85,98,105):
            d.line(x,96,x,93,CREAM,.45)
        d.end()


def floor(d, n):
    d.box(7,119,283,30,["#aeb4a2","#bda78c","#839d96"][n])
    d.path("M7 125 H290 V127 H7Z",CREAM)
    d.box(7,127,283,1.15,INK)
    for base in (-27,90,207):
        for x in (1,20,39,58,77,96,116):
            d.line(base+x,128,base+x-10,149,INK,.27)
    d.line(7,139,290,139,INK,.32)
    d.line(7,146,290,146,INK,.22)


def train(d):
    d.path("M7 114 L7 94 Q15 83 28 83 H268 Q280 83 290 95 V116 Z","#385755")
    d.box(7,91,283,18,"#c6c0a7")
    for base in (-27,90,207):
        for x in (4,22,40,70,88,106):
            d.box(base+x,93,14,10,"#516f6d",1.3)
            d.path(f"M{base+x+2} 101 l5 -6 h2 l-5 6 Z","#b6cebb")
            if x in (22,70,106):
                d.circle(base+x+10.3,97.8,1.3,"#385755")
                d.path(f"M{base+x+7} 102 Q{base+x+7.7} 98.6 {base+x+10.2} 99.1 Q{base+x+12.4} 99.1 {base+x+13.1} 102Z","#385755")
        for x in (58,63):
            d.box(base+x,92,4.2,16,INK,.5)
            d.box(base+x+.7,94,2.8,8,"#9bb2a7",.4)
    d.box(7,109,283,1.7,RED)
    d.box(7,114,283,2.8,INK)
    for x in (95,107,190):
        d.line(x,89,x+12,89,CREAM,.5)


def clock(d, x):
    d.line(x,43,x,61,INK,1.1)
    d.circle(x,67.5,8.7,INK)
    d.circle(x,67.5,7.7,CREAM)
    for i in range(12):
        t=i*math.pi/6
        d.line(x+6.4*math.cos(t),67.5+6.4*math.sin(t),x+7.1*math.cos(t),67.5+7.1*math.sin(t),INK,.45)
    # 17:42. One hand falls on either side of the fold.
    for degrees, length, color, width in ((252,5.6,RED,.66),(171,3.6,INK,.92)):
        t = math.radians(degrees)
        d.line(x,67.5,x+length*math.sin(t),67.5-length*math.cos(t),color,width)
    d.circle(x,67.5,.8,INK)


def traveler(d, x, y, facing, kind, state, scale=1):
    """A long rust coat with scarf, and a blue jacket with a satchel."""
    d.start(f'transform="translate({x} {y}) scale({scale*facing} {scale})"')
    skin = "#eeb18b" if not kind else "#b57857"
    coat = RED if not kind else "#405b62"
    d.path("M-11 0 Q-5 -2 7 -1 L13 0.3 Q2 2 -12 .8Z","#435652")
    d.path("M-5 -17 L-.6 -16 L-2 -1.2 L-5.5 -1.2Z",INK)
    d.path("M.2 -16 L4 -15 L5.8 -2 L3 -1.4Z","#3b4748")
    d.path("M-5.6 -2 L-1.9 -2 L.6 -.5 Q1.2 .2 -.5 .4 H-6.2Z",INK)
    d.path("M2.7 -2 L6.2 -2 L8.5 -.7 Q9.4 .5 7.4 .5 H2.6Z",INK)
    d.path("M-2 -34 L3 -34 L4 -30 L-1 -28Z",skin)
    if kind:
        d.path("M-6 -30 Q-1 -32 3 -30 L6 -25 L6.4 -15 Q1 -13.6 -6.2 -15.8 L-7.1 -23Z",coat,INK,.6)
        d.path("M-5 -29 L2.5 -16",stroke="#c3a073",width=1)
        d.path("M-7 -20 Q-3 -21 -1 -19 L-1.5 -14.5 L-8 -14Z","#9c6a47",INK,.45)
        d.path("M-6.9 -18.9 L-2.1 -18.3",stroke=CREAM,width=.32)
    else:
        d.path("M-5 -30 Q-2 -31.5 2 -30 L4.4 -27.6 L4 -23 L7 -13.5 Q.5 -11 -9 -14.1 L-7 -25Z",coat,INK,.65)
        d.path("M-.8 -28 L.5 -13.3 M-5.5 -22 L-6.8 -15 M1.5 -22 L4 -22.4",stroke="#893d37",width=.55)
        d.path("M-5 -31 Q-3 -29 1 -30 L2.7 -28.3 L-3.7 -27.6 L-11 -24 L-9.4 -26.1 L-13 -26.5Z","#e7b14f",INK,.36)
    d.path("M-3.3 -38 Q-1.7 -41 1.5 -39 L3 -36.8 L4.3 -35.3 L3 -34.9 Q3 -32.6 .8 -32.8 L-2.4 -33.7Z",skin,INK,.52)
    if kind:
        d.path("M-4.2 -36.4 Q-5.2 -40 -2.3 -41.1 Q1.1 -43 3.4 -39.1 L5.6 -38.2 L1.4 -37.6 L-2 -37.9 L-2.4 -35.3Z",INK)
    else:
        d.path("M-3.7 -33.6 Q-6.5 -36.8 -3.5 -40.5 Q.8 -43.1 3.3 -38.7 L1 -37.4 L-1.5 -37.2 L-2.6 -33.3Z",INK)
        d.circle(-4,-36.3,2.4,INK)
    d.circle(2.1,-36.1,.31,INK)
    if state == 0:
        end=(6,-20) if kind else (7,-24)
    elif state == 1:
        end=(14,-27)
    else:
        end=(12.7,-24) if kind else (9,-24)
    u,v=end
    d.path(f"M1 -29 Q3.5 -29 4.6 -27 L6 -24 L{u-1.5} {v-1.2} L{u} {v+1} L5 {v+2.5} L.1 -24.5Z",coat,INK,.62)
    d.path(f"M{u-1.2} {v-1.2} q1 -.5 2 .1 l1.8 -.8 q.7 .1 .6 .7 l-1.6 1.7 -2.2 .5Z",skin,INK,.34)
    d.end()


def bird(d, x):
    d.start(f'transform="translate({x} 0)"')
    d.path("M-14 103 L-2 106 L-7 93 L1 102 L9 90 L7 101 L15 96 L12 101 L16 102 L10 104 L3 111 L-2 109Z","#f5bc59",INK,.65)
    d.path("M-14 103 L-2 106 L3 111 M-7 93 L1 104 L-2 106 M9 90 L2 106 L7 101 M12 101 L10 104",stroke="#955931",width=.51)
    d.end()


def umbrella(d, x):
    d.start(f'transform="translate({x} 0)"')
    d.path("M-26 91 Q-19 76 -.7 74.5 Q16 74.5 26 91 Q20 87.9 15 91 Q6.6 87 0 91 Q-8 87 -15 91 Q-21 88.2 -26 91Z","#e7a847",INK,.75)
    d.path("M-26 91 Q-14 84.3 -.6 74.6 Q-10 79.5 -15 91 Q-21 88.2 -26 91Z","#c8663f")
    d.path("M0 91 Q.4 80.2 -.6 74.6 Q10 79.3 15 91 Q7 87.2 0 91Z","#f3ca75")
    d.line(-.6,74,-.6,72.8,INK,.7)
    d.end()


def art(d,n):
    d.start('clip-path="url(#scene)"')
    sky=["#f1d2a1","#ecdfbd","#bfd0bf"][n]
    d.box(7,43,283,106,sky)
    d.circle([151,165,154][n],[73,64,70][n],[21,14,19][n],["#ec9b64","#e8b274","#dbe0c2"][n])
    skyline(d,["#a8aa90","#b2a38d","#8fa7a1"][n])
    if n == 0:
        d.path("M6 43 H291 V46 H7Z",INK)
        for base in (-27,90,207):
            d.path(f"M{base} 44 l28 10 h86 l-17 -10 M{base+28} 54 l14 -10 m16 10 l14 -10 m13 10 l14 -10",stroke=INK,width=.75)
        train(d)
        clock(d,A)
        clock(d,B)
    elif n == 1:
        for base in (-27,90,207):
            d.start(f'transform="translate({base} 0)"')
            d.path("M-1 107 V77 Q0 58 20 55 L98 45 Q112 43 118 44",stroke="#776f61",width=1.3)
            d.path("M-1 98 V82 Q1 65 19 61 L98 49 Q108 47 118 47",stroke="#776f61",width=.5)
            for x in range(20,101,10):
                y=55-(x-20)*.13
                d.line(x,y,x-5,y+6,"#776f61",.46)
            d.end()
        d.box(7,111,283,4,"#718881")
        for x in (124,131,138,153,173,180,188):
            d.line(x,111,x-3,102,"#718881",.5)
        d.path("M110 101 Q147 74 162 81 T188 92",stroke="#8d7761",width=.43,extra='stroke-dasharray="1.2 1.9"')
        d.path("M153 81 l9 -6 -3 6 5 -3 -4 5Z",INK)
    else:
        d.path("M7 85 Q20 83 38 86 T70 85 T101 86 T141 85 T171 86 T205 85 T239 86 T272 84 L290 86 V93 H7Z","#9cb4ad")
        rng=random.Random(81)
        for k in range(235):
            x,y=rng.uniform(5,295),rng.uniform(42,117)
            length=rng.uniform(1.8,7.2)
            d.line(x,y,x-length*.4,y+length,"#8da6a3",.25 if k%4 else .42)
        for x in (32,149,266):
            d.box(x,80,1,34,INK)
            d.box(x-6,78.5,13,3.9,INK)
            d.line(x-5.2,80.3,x+5.8,80.3,CREAM,.38)
    if n != 0:
        d.box(7,115,283,1.1,INK)
        d.box(7,117.6,283,.6,INK)
    floor(d,n)
    if n == 0:
        traveler(d,73,129,1,0,n,1.05)
        traveler(d,224,129,-1,1,n,1.04)
    elif n == 1:
        # In the open sheet each angular outer shape continues into a ticket.
        d.path("M90 102 L102 101 L103 107 L90 108 Z M207 102 L196 101 L195 106 L207 108Z","#f5bc59",INK,.62)
        for x in (94,97,99.5,198,200,202.5):
            d.line(x,103,x-.35,105.5,INK,.31)
        for x,name in ((A,"left"),(B,"right")):
            d.start(f'clip-path="url(#{name})"')
            bird(d,x)
            d.end()
        traveler(d,64.7,131,1,0,n,1.02)
        traveler(d,233,131,-1,1,n,1.02)
    else:
        for x in (A,B):
            umbrella(d,x)
            if x == B:
                # The grip stays on the outer wing; the shaft tucks inside the pleat.
                d.path(f"M{x-.8} 90 L{x-.8} 104 Q{x-.8} 106.5 {x+.85} 105",stroke=INK,width=.78)
            else:
                d.path(f"M{x-.7} 90 L{x-3} 104 Q{x-3.3} 106 {x-4.6} 105",stroke=INK,width=.78)
        traveler(d,75.5,129,1,0,n,.96)
        traveler(d,221.5,129,-1,1,n,.96)
    d.end()


def marks(d):
    for x, label in ((A,"A"),(M,"M"),(B,"B")):
        d.path(f"M{x-1.05} 5.4 H{x+1.05} L{x} 7Z",INK)
        d.path(f"M{x-1.05} 199.8 H{x+1.05} L{x} 198.2Z",INK)
        for y0,y1 in ((7,10.5),(193.8,198)):
            attr='stroke-dasharray="1 .65"' if label=="M" else ''
            if label != "B":
                d.path(f"M{x} {y0} V{y1}",stroke=INK,width=.34,extra=attr)
        d.txt(x+1.8,8.1,label,2.5,family=MONO)
    d.txt(11.5,193.4,"正面朝上。A 山折，M 谷折。",2.85)
    d.txt(11.5,198.5,"把中段收在背面，让 A 贴到 B。",2.85)
    d.txt(101,193.4,"两条折线由上下标记确定。",2.7)
    d.txt(101,198.5,"B 只作对位。展开即可重读。",2.7)
    d.txt(220,193.5,"A4",2.65,family=MONO)
    d.txt(225,193.5,"横向  /  100% · 实尺校验",2.65)
    d.line(220,198,270,198,INK,.35)
    for x in range(220,271,5):
        d.line(x,198,x,196.5 if x%10==0 else 197.2,INK,.35)
    d.txt(272,198.8,"50 mm",2.5,family=MONO)


def plate(n):
    d=Drawing()
    d.add('<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">')
    d.add('<defs><clipPath id="scene"><rect x="7" y="43" width="283" height="106"/></clipPath><clipPath id="left"><rect x="0" y="0" width="90" height="210"/></clipPath><clipPath id="right"><rect x="207" y="0" width="90" height="210"/></clipPath></defs>')
    name,eng,time,left,center,right=STORIES[n]
    d.txt(7,15,"折起站台  /  月台短篇",3.35,weight="bold",spacing=.22)
    d.txt(149,15,"THE FOLDED PLATFORM",3,family=MONO,anchor="middle",spacing=.45)
    d.txt(290,15,f"LEAF  0{n+1} / 03",3,anchor="end",family=MONO)
    d.line(7,18,290,18,INK,.38)
    d.txt(7,35,name,14.4,family=SERIF,weight="bold")
    d.txt(42,34.7,eng,3,family=MONO,spacing=.25)
    d.txt(290,35,time.replace(".",":"),8.5,family=MONO,anchor="end")
    art(d,n)
    d.txt(7,157.2,f"第{'一二三'[n]}幕",3.2,color=RED,weight="bold")
    d.txt(290,157.2,"晚班列车 · 岸西站",3.1,anchor="end")
    d.txt(A-.6,175,left,8.2,anchor="end",family=SERIF,weight="bold")
    d.txt((A+B)/2,174.6,center,5.6,anchor="middle",family=SERIF)
    d.txt(B+.6,175,right,8.2,family=SERIF,weight="bold")
    d.line(7,185,290,185,INK,.36)
    marks(d)
    d.add('</svg>')
    return '\n'.join(d.parts)
