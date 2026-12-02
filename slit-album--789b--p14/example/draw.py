"""Draw the original six-frame paper-cut animation, Breach, with Pillow."""
from math import cos, sin, radians
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
SIZE = (1080, 540)
PAPER = '#fcf3dd'
OCEAN = '#146976'
INK = '#173443'
FOAM = '#e9f6dd'
SPICE = '#de6539'

# Hand-set body poses (rightward tilt is clockwise). The last pose dives under.
POSES = [(213, 408, -52), (303, 298, -44), (438, 224, -16),
         (593, 224, 18), (737, 294, 42), (836, 398, 62)]

def draw(index):
    im = Image.new('RGB', SIZE, PAPER)
    d = ImageDraw.Draw(im)
    d.ellipse((780, 49, 876, 145), fill='#efb150')
    # The distant shoal and the foreground water are distinct cutting planes.
    d.polygon([(0,344),(118,303),(223,322),(365,280),(506,344),
               (655,314),(795,329),(936,291),(1080,322),(1080,423),(0,423)],
              fill='#b5c5ad')
    x0, y0, degrees = POSES[index]
    angle = radians(degrees)
    def pos(p):
        x,y = p
        return (round(x0 + x*cos(angle) - y*sin(angle)),
                round(y0 + x*sin(angle) + y*cos(angle)))
    def shape(points, color):
        d.polygon([pos(p) for p in points],fill=color)
    shape([(-98,-3),(-166,-52),(-156,2),(-173,47),(-93,20)], SPICE)
    shape([(-38,-29),(-66,-82),(3,-55),(33,-29)], INK)
    shape([(-95,-6),(-46,-37),(28,-42),(78,-23),(109,0),
           (75,29),(15,42),(-58,31),(-99,18)], INK)
    shape([(-89,7),(-32,9),(15,4),(77,5),(99,0),(65,24),(13,36),(-49,24)], SPICE)
    shape([(-19,8),(25,9),(-15,47),(-29,54)], '#eeac54')
    cx,cy = pos((62,-12))
    d.ellipse((cx-9,cy-9,cx+9,cy+9),fill=PAPER)
    d.ellipse((cx-4,cy-4,cx+4,cy+4),fill=INK)
    # Surface clips the fish at entry and exit; separate wakes link the loop.
    surface = [(x, 384+round(6*sin(x/50))) for x in range(0,1081,4)]
    d.polygon(surface+[(1080,540),(0,540)],fill=OCEAN)
    d.line(surface,fill=FOAM,width=7)
    for px,py,length in [(70,446,69),(390,425,87),(668,468,141),(872,423,58),(195,494,127)]:
        d.rounded_rectangle((px,py,px+length,py+6),radius=3,fill='#78a89c')
    for k, xpos in enumerate([209,833]):
        activity = ([1,.82,.38,0,0,.26] if k==0 else [.25,0,0,.25,.68,1])[index]
        if activity:
            for direction in [-1,1]:
                ax=xpos+direction*40
                d.polygon([(ax,380),(ax+direction*55*activity,380-68*activity),
                           (ax+direction*10,380)], fill=FOAM)
            for dx,dy in [(-52,-53),(42,-61),(-79,-32)]:
                cx=xpos+dx*activity
                cy=380+dy*activity
                r=max(3,8*activity)
                d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=OCEAN)
    return im

if __name__=='__main__':
    (ROOT/'frames').mkdir(exist_ok=True)
    for i in range(6):
        draw(i).save(ROOT/'frames'/f'{i+1:02}.png',optimize=True)
