"""Draw two original spot-colour illustrations. All coordinates and forms are original."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

W,H=840,600
ROOT=Path(__file__).parent

def linocut(night):
    rng=random.Random(903 if night else 402)
    sky='#202c46' if night else '#f3bb7f'
    ink='#17263e' if night else '#1a4246'
    stone='#58939c' if night else '#a05d45'
    far='#495a75' if night else '#d48759'
    light='#f6dea5' if night else '#ffe6ad'
    water='#31546b' if night else '#55847a'
    img=Image.new('RGB',(W,H),sky)
    d=ImageDraw.Draw(img)
    def poly(points,color): d.polygon(points,fill=color)
    def line(points,color,width=2): d.line(points,fill=color,width=width,joint='curve')
    def circle(x,y,r,color): d.ellipse((x-r,y-r,x+r,y+r), fill=color)
    # Sky discs, ink hatching and sharp cloud shelves.
    if night:
        circle(620,129,62,light);circle(646,105,61,sky)
        for _ in range(105):
            x,y=rng.randrange(W),rng.randrange(280)
            if (x-625)**2+(y-126)**2<83**2: continue
            r=rng.choice((1,1,2,2,3));circle(x,y,r,'#d4d5bf')
        for x,y in [(93,57),(397,69),(558,204),(737,49),(177,168)]:
            line([(x-6,y),(x+6,y)],light);line([(x,y-6),(x,y+6)],light)
        line([(36,131),(113,102),(159,119),(219,71)],'#718795',1)
    else:
        circle(626,151,94,'#e6a065');circle(626,151,76,light)
        for x,y,span in [(18,160,166),(391,101,109),(723,69,72),(333,186,136),(106,73,129)]:
            for k in range(3):
                d.rounded_rectangle((x+14*k,y+8*k,x+span-20*k,y+8*k+2),radius=2,fill='#ffe1a5')
        for x,y in [(576,83),(409,146),(729,188),(450,130),(700,93)]:
            line([(x-10,y-3),(x-5,y-2),(x,y+2),(x+6,y-4),(x+10,y-5)],ink,2)
    # Multiple land silhouettes and a completely drawn sea.
    poly([(0,278),(66,255),(132,265),(202,230),(261,243),(337,210),(381,222),
          (415,202),(480,229),(558,212),(619,229),(682,206),(748,224),(840,198),(840,343),(0,343)],far)
    poly([(0,300),(94,282),(181,297),(230,280),(295,295),(359,270),(433,286),
          (502,259),(566,275),(635,254),(698,273),(771,243),(840,260),(840,348),(0,348)],stone)
    d.rectangle((0,313,W,H),fill=water)
    for row in range(30):
        y=317+row*8
        for _ in range(10):
            x=rng.randrange(-30,W); leng=rng.randrange(8,85)
            line([(x,y),(x+leng*.4,y-1),(x+leng,y)],rng.choice([far,sky,stone,light]),rng.choice((1,2)))
    # The same stepped headland runs across both images.
    coast=[(0,336),(66,319),(130,326),(183,305),(247,310),(292,294),(333,300),
           (402,286),(457,299),(498,297),(538,313),(570,322),(615,337),(575,341),
           (557,356),(509,359),(487,380),(452,378),(398,404),(364,403),(319,429),
           (294,428),(249,454),(206,461),(174,478),(119,485),(65,512),(0,521)]
    poly(coast,ink)
    for _ in range(100):
        x=rng.randrange(0,480); y=rng.randrange(325,485)
        if img.getpixel((x,y))==tuple(bytes.fromhex(ink[1:])):
            line([(x,y),(x+5,y-3),(x+12,y-5)],stone,2)
    if not night:
        # Tapered striping follows the changing width of the tower.
        poly([(203,304),(218,130),(266,130),(281,310)],light)
        for y1,y2 in [(174,201),(237,261)]:
            def limits(y): return (218-(y-130)*.085,266+(y-130)*.085)
            a,b=limits(y1);c,e=limits(y2)
            poly([(a,y1),(b,y1),(e,y2),(c,y2)],'#b5553d')
        poly([(257,131),(266,131),(281,310),(267,309)],'#9c7054')
        d.rectangle((214,106,270,132),fill=ink)
        d.rectangle((220,108,264,130),fill=light)
        for x in (228,242,255):line([(x,106),(x,132)],ink,3)
        poly([(206,106),(241,82),(276,106)],ink);line([(241,83),(241,72)],ink,3)
        d.rectangle((207,133,277,139),fill=ink)
        d.rectangle((232,280,245,305),fill=ink)
        d.rectangle((235,213,244,226),fill=ink)
        d.rectangle((290,272,361,301),fill=light)
        poly([(283,273),(304,252),(355,252),(370,273)],'#b5553d')
        d.rectangle((324,281,334,300),fill=ink)
        d.rectangle((339,279,348,286),fill=ink)
    else:
        # Observatory rotunda with copper dome and a thin angled observing slit.
        d.rectangle((175,224,350,305),fill=light)
        d.pieslice((159,122,366,325),180,360,fill=stone)
        d.arc((159,122,366,325),180,360,fill=light,width=4)
        d.arc((186,122,341,328),180,304,fill='#295969',width=4)
        d.arc((207,123,321,325),180,291,fill='#295969',width=3)
        poly([(284,126),(298,131),(264,224),(247,224)],ink)
        line([(299,132),(266,223)],light,3)
        d.rectangle((156,222,369,231),fill=ink)
        for x in range(182,342,21):
            d.rectangle((x,247,x+9,275),fill=ink)
            line([(x+1,261),(x+9,261)],stone)
        d.rectangle((230,279,256,305),fill=ink)
        line([(399,290),(399,186)],light,3)
        for i in range(3):line([(387-i*4,227+i*9),(411+i*4,211+i*9)],light)
        circle(399,185,3,light)
    # Broken surf strokes and foreground rocks hold the lower edge.
    poly([(0,551),(51,536),(96,546),(153,517),(188,523),(213,506),(258,510),
          (300,497),(343,507),(390,488),(435,510),(481,504),(537,529),(588,532),
          (648,552),(706,545),(755,559),(812,551),(840,562),(840,600),(0,600)],ink)
    for _ in range(75):
        x=rng.randrange(W); y=rng.randrange(530,600)
        if img.getpixel((x,y))==tuple(bytes.fromhex(ink[1:])): line([(x,y),(x+9,y-2)],stone,2)
    # A boat on the open water gives an off-centre orientation landmark.
    bx,by=(688,405) if night else (665,393)
    poly([(bx-26,by),(bx+27,by),(bx+16,by+9),(bx-15,by+9)],ink)
    line([(bx,by),(bx,by-46)],ink,2)
    poly([(bx-3,by-40),(bx-4,by-3),(bx-23,by-5)],light)
    poly([(bx+3,by-31),(bx+22,by-4),(bx+3,by-3)],stone)
    return img

if __name__=='__main__':
    linocut(False).save(ROOT/'beacon.png')
    linocut(True).save(ROOT/'observatory.png')
