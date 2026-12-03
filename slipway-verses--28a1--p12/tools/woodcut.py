"""Draw an original two-ink relief print of empty slipway rails, with seeded knife marks."""
from pathlib import Path
from random import Random
from PIL import Image, ImageDraw
from math import cos, sin, pi

rng = Random(312)
size = (800, 540)
paper, sea, dark, red = "#d9cba6", "#7f9488", "#1c3939", "#b95c39"
art = Image.new("RGB", size, paper)
d = ImageDraw.Draw(art)
def line(points, ink, w=2):
    d.line(points, fill=ink, width=w, joint="curve")
def poly(points, ink):
    d.polygon(points, fill=ink)
def beam(a,b,ink,w):
    line([a,b],ink,w)
for i in range(1250):
    x, y = rng.randrange(800), rng.randrange(255)
    line([(x,y),(x+rng.randrange(3,27),y-rng.randrange(0,3))], "#c0bca1",1)
d.ellipse((513,43,652,183), fill=red)
for i in range(26):
    y = rng.randrange(55,178); x = rng.randrange(515,645)
    if (x-582)**2+(y-113)**2<60**2:
        line([(x,y),(x+rng.randint(3,15),y)], "#c77b50",1)
# Far bank, piers and low sheds
poly([(0,229),(80,222),(104,215),(124,222),(178,214),(229,221),(280,203),(321,219),
      (374,210),(430,222),(475,218),(517,224),(551,216),(583,223),(631,205),(656,215),
      (689,207),(731,214),(760,206),(800,213),(800,244),(0,244)],sea)
for x in range(27,780,63):
    y = rng.randint(217,225); line([(x,y),(x,y-13)],dark,2)
d.rectangle((0,233,800,540), fill=sea)
for i in range(900):
    x,y=rng.randrange(800),rng.randrange(234,540)
    line([(x,y),(x+rng.randint(4,max(6,int((y-210)/4))),y+rng.choice([-1,0,0,1]))], rng.choice([paper,paper,dark]), rng.choice([1,1,2]))
# A timber wharf projecting from left
poly([(0,249),(242,239),(364,239),(250,259),(0,281)],dark)
for x in (19,94,164,236):
    beam((x,257),(x-4,291-x//12),dark,7)
# Crane portal truss with lattice leg and suspended hook
poly([(25,235),(55,121),(78,118),(56,236)],dark)
poly([(117,235),(83,119),(99,116),(144,235)],dark)
beam((48,170),(119,171),dark,8); beam((53,158),(112,157),dark,5)
poly([(44,118),(56,87),(94,81),(126,94),(111,130),(71,137)],dark)
poly([(59,93),(85,89),(89,104),(55,111)],paper)
beam((78,118),(277,15),dark,12); beam((86,92),(278,13),dark,5)
for n in range(12):
    t=n/12; s=(n+1)/12
    line([(86+192*t,92-79*t),(78+199*s,118-103*s),(86+192*s,92-79*s)],dark,3)
beam((272,18),(272,119),dark,2);beam((279,16),(278,119),dark,2)
line([(269,117),(280,118),(277,128),(271,130),(268,126)],dark,3)
for t in range(8):
    y=148+10*t; x=60-(y-148)*.20
    beam((x,y),(x+8,y-7), paper,2)
# Mid-distance second crane
for a,b,w in [((414,228),(422,157),5),((436,228),(425,157),5),((420,164),(487,115),5),((423,151),(487,115),3),((480,122),(480,169),1)]:
    beam(a,b,dark,w)
# Lower machinery shed and timber shore
poly([(0,320),(132,283),(223,287),(271,273),(335,285),(373,279),(417,287),(442,283),(502,292),
      (800,388),(800,540),(0,540)],dark)
# Empty slipway opening to water, rails converging at a low vanishing point
poly([(416,272),(468,270),(787,540),(0,540)],paper)
for i in range(600):
    y=rng.randrange(273,540); t=(y-272)/268
    l=416*(1-t); r=468+319*t; x=rng.randint(int(l),int(r))
    line([(x,y),(x+rng.randrange(2,13),y-rng.randrange(0,3))],sea,1)
for n in range(1,20):
    t=(n/19)**1.85; y=272+268*t
    l=416*(1-t); r=468+319*t
    poly([(l,y),(r,y-1-t*3),(r+3,y+1+12*t),(l-6,y+4+11*t)],dark)
    beam((l+5,y+1),(r-3,y-1-t*3),sea,1+int(2*t))
for xend,xstart in [(82,425),(694,461)]:
    beam((xstart,271),(xend,544),dark,8)
    beam((xstart-1,271),(xend-4,544),paper,2)
# Marks gouged in foreground banks, line up along banks rather than random noise across rails
for i in range(430):
    x,y = rng.randrange(800),rng.randrange(291,540)
    t=(y-272)/268
    if x<416*(1-t)-9 or x>468+319*t+8:
        line([(x,y),(x+rng.randint(3,17),y-rng.randint(0,4))],rng.choice([sea,sea,paper]),1)
art.save(Path(__file__).resolve().parents[1]/"assets/empty-slipway.png",optimize=True)
