"""Draw an original, reproducible linocut-inspired hill panorama with SVG paths."""
import math, random
from pathlib import Path
r=random.Random(2441)
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 560" preserveAspectRatio="xMidYMid slice">']
def path(points, color, stroke=None, width=1, close=True):
    d='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in points)+(' Z' if close else '')
    out.append(f'<path d="{d}" fill="{color}" stroke="{stroke or "none"}" stroke-width="{width}" stroke-linejoin="round"/>')
def curve(d,c,w):out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')
out.append('<rect width="840" height="560" fill="#e2d8ae"/><circle cx="717" cy="76" r="33" fill="#d88d4f"/>')
for i in range(22):
    x=r.choice([r.uniform(-30,190),r.uniform(570,825)]);y=r.uniform(18,106);length=r.uniform(5,50)
    curve(f'M{x:.1f} {y:.1f} q{length/2:.1f} -1 {length:.1f} 0','#c2ba96',.85)
def peaks(anchors,base,shade,snow):
    ridge=[]
    for (x,y),(u,v) in zip(anchors,anchors[1:]):
        steps=math.ceil((u-x)/4)
        for k in range(steps):
            p=k/steps;ridge.append((x+(u-x)*p,y+(v-y)*p+r.uniform(-2.4,2.4)))
    ridge.append(anchors[-1]);path(ridge+[(900,560),(-40,560)],base)
    for j in range(1,len(anchors)-1):
        x,y=anchors[j]; left=anchors[j-1]; right=anchors[j+1]
        if y<left[1] and y<right[1]:
            span=right[0]-x; h=right[1]-y
            path([(x,y),(x+span*.09,y+h*.19),(x+span*.05,y+h*.23),(x+span*.30,y+h*.57),(x+span*.16,y+h*.49),(x+span*.36,y+h*.91),(x+span*.7,y+h*1.32),right],shade)
            if snow:
                lx=(left[0]-x)*.57;rx=span*.42
                path([(x+lx,y+(left[1]-y)*.57),(x,y),(x+rx,y+h*.42),(x+span*.14,y+h*.30),(x+span*.18,y+h*.45),(x+span*.02,y+h*.19),(x+lx*.34,y+h*.34),(x+lx*.31,y+h*.22),(x+lx*.72,y+h*.46),(x+lx*.59,y+h*.32)],snow)
            for k in range(13):
                p=(k+1)/16; sx=x+(left[0]-x)*p; sy=y+(left[1]-y)*p+4
                dx=r.uniform(5,16);dy=r.uniform(11,38)
                curve(f'M{sx:.1f} {sy:.1f} l{-dx:.1f} {dy:.1f} l2 -1',shade,.9)
peaks([(-40,140),(42,66),(82,102),(117,57),(162,88),(232,31),(292,106),(354,61),(428,100),(493,42),(546,90),(616,55),(662,98),(729,24),(782,81),(809,63),(900,134)],'#a2b09b','#869987','#e7dfc3')
peaks([(-40,202),(24,131),(69,158),(127,90),(195,174),(253,120),(322,161),(394,85),(470,169),(541,105),(594,130),(652,87),(711,168),(790,96),(900,186)],'#759181','#526f66','#c4c7ad')
def terraces(base,amp,frequency,phase,color,edge,hatches):
    def yy(x):return base+amp*math.sin(x/frequency+phase)+amp*.27*math.sin(x/(frequency*.42)+phase)
    points=[(x,yy(x)) for x in range(-40,902,5)]
    path(points+[(900,560),(-40,560)],color)
    path(points,'none',edge,1.5,False)
    for j in range(hatches):
        x=r.uniform(-10,850);y=yy(x)+r.uniform(3,50)
        curve(f'M{x:.1f} {y:.1f} l{r.uniform(3,9):.1f} {-r.uniform(1,5):.1f}',edge,.9)
    return yy
terraces(186,31,101,1.1,'#507864','#90a189',420)
terraces(218,35,109,1.6,'#2c5146','#839981',490)
terraces(279,43,108,-2.1,'#73876b','#a5ad82',460)
terraces(321,60,122,1.3,'#3e6852','#8c9e78',470)
for j in range(7):
    terraces(356+j*12,40-j*.6,103+j*1.5,1.54+j*.12,['#71845e','#879269','#697f60','#657e62','#829269','#758b66','#526f54'][j], '#a7ad7e',130)
land=terraces(477,35,119,-1.0,'#284f42','#91a079',370)
def pine(x,y,h):
    pts=[(x,y-h)]
    for side in (1,-1):
        half=[(x+side*w*h,y-h+t*h) for w,t in ((.06,.28),(.035,.26),(.12,.47),(.07,.44),(.17,.67),(.095,.63),(.21,.87),(.03,.82),(.024,1))]
        pts+=half if side==1 else half[::-1]
    path(pts,'#234b40')
for i in range(60):
    x=r.choice([r.uniform(-15,170),r.uniform(650,870)]);y=land(x)-r.uniform(-7,6)
    pine(x,y,r.uniform(14,50))
out.append('</svg>')
Path(__file__).with_name('hills.svg').write_text(''.join(out))
