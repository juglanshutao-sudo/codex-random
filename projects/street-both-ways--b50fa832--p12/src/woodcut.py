"""Draw an original four-colour ferry print, with deterministic hand-cut marks."""
from PIL import Image, ImageDraw
from pathlib import Path
import random

def plate():
    r = random.Random(1947)
    w,h = 840,640
    paper="#dfb77a"; light="#f5d49b"; ink="#163b42"; blue="#47717a"; rust="#be5b39"
    im=Image.new('RGB',(w,h),paper); d=ImageDraw.Draw(im)
    def poly(points,col): d.polygon(points,fill=col)
    def line(points,col,width=1): d.line(points,fill=col,width=width)
    def box(rect,col): d.rectangle(rect,fill=col)
    # Distant weather bands and a low round sun.
    d.ellipse([497,65,724,292],fill=rust)
    for i in range(490):
        x=r.randrange(w); y=r.randrange(22,299); le=r.randrange(4,42)
        if (x-611)**2+(y-179)**2<110**2:
            if i%3==0: line([(x,y),(x+le//2,y-1)],paper,1)
        else: line([(x,y),(x+le,y-1)],light,1)
    for x in range(-10,865,5):
        y=277+int(9*__import__('math').sin(x/70))
        line([(x,y+r.randrange(-4,4)),(x+5,302)],blue,4)
    # The riverside terrace, irregular roof and window marks receding right.
    for x,ww,hh,base in [(-20,98,220,325),(74,57,195,322),(127,81,162,319),(201,51,137,316),(247,69,93,313),(310,38,88,310),(345,37,64,307),(383,27,50,304),(410,18,41,302),(432,20,30,299)]:
        t=base-hh; poly([(x,t+6),(x+ww*.35,t-8),(x+ww,t+8),(x+ww,base),(x,base+3)],ink)
        poly([(x+ww*.72,t+4),(x+ww,t+8),(x+ww,base),(x+ww*.72,base)],blue)
        line([(x-2,t+5),(x+ww*.35,t-10),(x+ww+3,t+7)],light,2)
        for row in range(2,hh-10,21 if ww>50 else 17):
            for k in range(5, int(ww*.7)-4,17 if ww>50 else 12):
                box((x+k,t+row+8,x+k+5,t+row+16),paper)
                line([(x+k,t+row+17),(x+k+8,t+row+17)],blue)
        for j in range(5,hh,5):
            line([(x+ww*.76,t+j+3),(x+ww-3,t+j+4)],ink)
    # Wharves across the river; wet reflections.
    poly([(-10,322),(630,294),(840,300),(840,640),(0,640)],blue)
    for i in range(2900):
        y=r.randint(300,638); x=r.randint(-25,840); le=r.randint(2,22)+int((y-300)/20)
        line([(x,y),(x+le,y-r.choice([0,0,1,2]))],r.choice((ink,blue,paper,blue)),r.choice((1,1,2)))
    for i in range(410):
        y=r.randint(297,412); x=int(r.gauss(611,(y-290)/3+15))
        line([(x,y),(x+r.randrange(5,27),y-1)],light,2)
    # Main ferry: high pointed bow facing the mouth of the river.
    poly([(174,432),(582,411),(694,387),(652,437),(605,463),(299,506),(222,487)],ink)
    poly([(201,444),(592,423),(664,402),(654,418),(593,442),(236,480)],rust)
    line([(219,470),(588,433),(652,415)],light,3)
    for j in range(7):
        line([(255+j*6,490+j),(599,450+j),(632,438+j)],blue,2)
    poly([(230,374),(550,354),(609,382),(589,422),(228,451)],paper)
    poly([(545,356),(613,380),(592,422),(546,425)],blue)
    for k in range(10):
        x=241+k*30;y=383-k*2
        poly([(x,y),(x+20,y-1),(x+18,y+30),(x,y+32)],ink)
        line([(x+14,y+4),(x+3,y+22)],blue,2)
    for k in range(3):
        x=551+17*k; y=367+5*k
        poly([(x,y),(x+10,y+5),(x+7,y+25),(x-1,y+21)],ink)
    poly([(205,373),(541,349),(623,377),(588,384),(225,391)],ink)
    line([(207,371),(541,347),(625,375)],light,4)
    poly([(310,335),(454,327),(489,347),(486,355),(312,365)],light)
    for k in range(6):
        x=320+k*22;y=338-k
        box((x,y,x+14,y+15),ink)
    poly([(298,332),(455,322),(490,340),(477,343),(310,341)],ink)
    box((388,295,397,330),ink); line([(391,294),(391,251)],ink,2)
    poly([(393,254),(424,256),(414,261),(394,263)],rust)
    for a,b in [((390,260),(301,332)),((392,260),(489,339))]:line([a,b],ink,2)
    for j in range(12):
        x=232+30*j; y=439-2*j;line([(x,y),(x,y-12)],ink,2)
    line([(220,427),(568,403),(620,392)],ink,2)
    # Mooring line from bollard crosses the print; thick wooden jetty.
    poly([(0,475),(366,637),(0,640)],ink)
    for j in range(12):
        line([(0,487+j*16),(337-j*6,638)],paper,2)
    for j in range(18):
        x=r.randrange(10,214);y=r.randrange(550,640)
        if y>475+.44*x: line([(x,y),(x+18,y+7)],blue,2)
    poly([(30,519),(32,446),(61,432),(78,447),(73,536)],ink)
    d.ellipse([26,426,80,452],fill=ink,outline=light,width=3)
    line([(33,448),(33,510)],paper,3)
    line([(53,453),(115,468),(170,472),(218,458)],ink,6)
    line([(53,452),(115,467),(170,471),(218,457)],paper,2)
    # Rigging and a few unprinted dry-brush specks.
    line([(0,60),(115,123),(230,165),(368,203)],ink,2)
    line([(0,68),(107,128),(224,169),(368,203)],ink)
    for x,y in [(593,98),(635,113),(656,92),(470,115)]:
        line([(x-9,y-3),(x-2,y),(x,y+2),(x+5,y-3),(x+11,y-4)],ink,2)
    for i in range(25000):
        x=r.randrange(w);y=r.randrange(h)
        current=im.getpixel((x,y)); delta=r.choice([-12,-9,9,12])
        d.point((x,y),fill=tuple(max(0,min(255,c+delta)) for c in current))
    return im
if __name__=='__main__':
    plate().save(Path(__file__).with_name("ferry.webp"),quality=89,method=6)
