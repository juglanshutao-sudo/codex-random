"""Draw three original two-colour postage engravings. Rebuild with Pillow >= 10."""
from pathlib import Path
import math
import random
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
W, H, S = 600, 220, 2
PAPER = '#eddcb5'
def plate(number, ink, shadow):
    r = random.Random(625 + number)
    im = Image.new('RGB', (W*S,H*S), PAPER)
    d = ImageDraw.Draw(im)
    def points(pts): return [(int(x*S), int(y*S)) for x,y in pts]
    def line(pts, c=ink, w=1):
        d.line(points(pts), fill=c, width=max(1,round(w*S)), joint='curve')
    def poly(pts,c): d.polygon(points(pts),fill=c)
    def ellipse(x,y,rx,ry,c,outline=None):
        d.ellipse((int((x-rx)*S),int((y-ry)*S),int((x+rx)*S),int((y+ry)*S)),fill=c,outline=outline,width=S)
    def hill(y0,amp,phase,c):
        xs=list(range(-5,W+10,4))
        verts=[(x,y0+amp*(.64*math.sin(x/76+phase)+.36*math.sin(x/31+phase))) for x in xs]
        poly(verts+[(W+10,H+5),(-5,H+5)],c)
        return verts
    def pine(x,y,h,c):
        poly([(x,y-h),(x-h*.2,y-h*.53),(x-h*.13,y-h*.54),(x-h*.29,y-h*.24),(x-h*.17,y-h*.3),(x-h*.35,y),(x+h*.32,y),(x+h*.15,y-h*.31),(x+h*.26,y-h*.25),(x+h*.12,y-h*.56),(x+h*.19,y-h*.52)],c)
        line([(x,y-h*.25),(x,y+3)],c,1.5)
    # Open sky with cut lines interrupted at cloud edges.
    for y in range(4,136,5):
        for _ in range(3):
            x=r.uniform(0,W); dx=r.uniform(12,70)
            line([(x,y),(x+dx*.6,y-0.5),(x+dx,y)],shadow,.67)
    ellipse([450,120,422][number],[43,45,45][number],31,31,shadow)
    for i in range(5):
        x=r.randint(-20,490); y=r.randint(10,65)
        for j in range(4):
            line([(x-j*5,y+j*3),(x+16,y+j*3),(x+23,y+j*3-2),(x+47+j*3,y+j*3-2)],ink,.7)
    if number==0:
        hill(127,11,2,shadow)
        for y in range(147,223,5):
            for x in range(-8,616,27):
                xx=x+r.randrange(9); line([(xx,y),(xx+9,y-1),(xx+20,y)],ink,.8)
        # Rocky headland and lighthouse.
        ridge=[(-5,178),(54,169),(105,171),(164,153),(231,145),(282,148),(310,144),(350,155),(383,163),(429,170),(451,177),(473,181),(455,187),(320,189),(239,199),(123,206),(-5,225)]
        poly(ridge,ink)
        for _ in range(140):
            x=r.uniform(30,440); y=r.uniform(151,194)
            if im.getpixel((int(x*S),int(y*S))) == tuple(bytes.fromhex(ink[1:])):
                line([(x,y),(x-7,y+4)],shadow,1)
        poly([(235,149),(247,76),(272,76),(285,150)],PAPER)
        poly([(263,76),(272,76),(285,150),(269,150)],shadow)
        line([(235,149),(247,76),(272,76),(285,149)],ink,2)
        poly([(244,93),(275,93),(278,107),(242,107)],ink)
        poly([(239,126),(280,126),(282,136),(238,136)],ink)
        poly([(245,151),(246,141),(254,138),(258,141),(258,151)],ink)
        poly([(240,77),(279,77),(279,73),(240,73)],ink)
        poly([(242,61),(260,48),(278,61)],ink)
        line([(260,50),(260,41)],ink,2)
        for x in [246,254,264,273]: line([(x,62),(x,74)],ink,2)
        line([(242,62),(277,62)],ink,2)
        poly([(288,143),(288,122),(313,108),(340,122),(340,149)],PAPER)
        poly([(284,123),(311,105),(341,117),(350,127),(314,119),(289,127)],ink)
        for x in (299,315,330): poly([(x,128),(x+5,128),(x+5,136),(x,136)],ink)
        for x,y in [(357,37),(387,44),(76,47),(89,51)]:
            line([(x-7,y),(x-3,y),(x,y+3),(x+3,y),(x+7,y-2)],ink,1.4)
    elif number==1:
        hill(112,18,2,shadow)
        for i in range(70):
            x=i*9+r.randrange(8); pine(x,137+r.randrange(12),r.randrange(12,34),shadow)
        hill(166,12,2,ink)
        poly([(154,166),(154,108),(208,79),(269,105),(269,167)],PAPER)
        poly([(147,107),(208,73),(270,97),(286,111),(211,88),(155,115)],ink)
        poly([(266,160),(266,105),(312,111),(312,162)],shadow)
        for y in range(114,164,5): line([(157,y),(264,y-1)],ink,.85)
        for x in [166,187,221,246]:
            poly([(x,117),(x+10,117),(x+10,134),(x,134)],ink)
            line([(x+5,117),(x+5,134)],PAPER,.8)
        poly([(194,165),(194,143),(212,141),(212,165)],ink)
        ellipse(290,151,24,24,ink)
        ellipse(290,151,19,19,PAPER)
        for i in range(10):
            t=i*2*math.pi/10; line([(290,151),(290+19*math.cos(t),151+19*math.sin(t))],ink,2.4)
        ellipse(290,151,5,5,ink)
        stream=[(278,174),(366,184),(339,193),(266,203),(298,217),(473,222),(378,204),(413,187),(308,173)]
        poly(stream,shadow)
        for x in [24,54,87,111,358,390,437,468,522,560,589]:
            h=r.randint(37,85); y=163+r.randrange(14); pine(x,y,h,ink)
            for i in range(3): line([(x,y-h*.55+i*h*.16),(x-h*.12,y-h*.39+i*h*.16)],shadow,1.2)
        for i in range(140):
            x=r.randrange(W); y=r.randrange(177,221); line([(x,y),(x+9,y-1)],shadow,.8)
    else:
        peaks=[(-5,135),(43,105),(78,117),(145,46),(202,103),(229,76),(265,111),(317,65),(343,84),(370,57),(454,130),(503,86),(541,104),(600,62),(605,220),(-5,220)]
        poly(peaks,shadow)
        for x,y in [(145,46),(229,76),(317,65),(370,57),(503,86),(600,62)]:
            poly([(x,y),(x+35,y+43),(x+16,y+31),(x+12,y+34),(x+2,y+13),(x-6,y+24),(x-13,y+22),(x-31,y+39)],PAPER)
            for j in range(3,27,5): line([(x+j,y+j*1.5+7),(x+j+12,y+j*1.5+25)],ink,.8)
        hill(158,17,.6,ink)
        poly([(236,150),(236,125),(245,118),(301,118),(309,126),(309,154)],PAPER)
        line([(233,128),(309,128)],ink,2)
        ellipse(271,116,33,34,ink)
        poly([(236,115),(306,115),(306,128),(235,128)],PAPER)
        for j in [-19,-8,5,17]:
            line([(271+j*.32,86),(271+j*.7,95),(271+j,113)],shadow,1.45)
        line([(234,115),(308,115)],ink,3)
        for x in range(244,301,9): poly([(x,132),(x+4,132),(x+4,140),(x,140)],ink)
        for i in range(220):
            x=r.randrange(W); y=r.randrange(161,224); line([(x,y),(x+8,y-4),(x+14,y-4)],shadow,.9)
        for x in [9,33,65,474,495,537,558,591]:
            pine(x,170,r.randint(18,41),ink)
    # Small irregular marks simulate ink breaks; deterministic paper texture.
    for _ in range(5100):
        x=r.randrange(W*S); y=r.randrange(H*S)
        cr=im.getpixel((x,y)); d.point((x,y),fill=tuple(max(0,min(255,q+r.randrange(-15,16))) for q in cr))
    im.resize((W,H),Image.Resampling.LANCZOS).save(OUT / ('coast','mill','summit')[number].__add__('.webp'),quality=89,method=6)

if __name__=='__main__':
    for i,(ink,tint) in enumerate([('#174e4c','#8daea0'),('#875321','#c2a162'),('#80433d','#cc9b80')]):
        plate(i,ink,tint)
