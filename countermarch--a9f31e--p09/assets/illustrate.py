"""Draw the original coastal engraving, cartographic field and beacon counters."""
from PIL import Image, ImageDraw, ImageFilter
import random, math
from pathlib import Path
out=Path(__file__).resolve().parent
random.seed(91)
cream='#f4f0e4'; ink='#244648'; rust='#b65538'
S=3
def surface(w,h,bg):
    global img,d
    img=Image.new('RGBA',(w*S,h*S),bg);d=ImageDraw.Draw(img)
def coords(points):return [(round(x*S),round(y*S)) for x,y in points]
def line(points,c=ink,w=0.8):d.line(coords(points),fill=c,width=max(1,round(w*S)),joint='curve')
def poly(points,c,stroke=None,w=.8):
    d.polygon(coords(points),fill=c)
    if stroke: line(points+[points[0]],stroke,w)
def oval(box,c,stroke=None,w=.8):d.ellipse([round(v*S) for v in box],fill=c,outline=stroke,width=max(1,round(w*S)))
def save(name,w,h):img.resize((w*2,h*2),Image.Resampling.LANCZOS).save(out/name,optimize=True)
# A horizontal copperplate-like seascape. Irregular wavelets follow the horizon.
surface(450,145,(0,0,0,0))
oval([235,17,302,84], '#c36b48')
for i in range(13):
    yy=51+i*2.5
    dx=math.sqrt(max(0,33.5**2-(yy-50.5)**2))
    line([(268.5-dx,yy),(268.5+dx,yy)],cream,.7+i/18)
for j in range(30):
    y=82+j*1.8
    x=random.uniform(3,40)
    while x<449:
        length=random.uniform(2,32)*(1+j/100)
        furthest=min(450,x+length)
        pts=[(xx,y+math.sin(xx*.16+j*.71)*(.22+j/90)) for xx in range(round(x),round(furthest)+1,2)]
        if len(pts)>1:line(pts,random.choice(['#5e7771','#73857d','#47655f']),random.uniform(.35,.82))
        x+=length+random.uniform(2,20)
# Offset headlands and their gently hatched cliff faces.
def coast(points,bottom,color,strength):
    shape=points+[(points[-1][0],bottom),(points[0][0],bottom)]
    poly(shape,color,ink,.7)
    for i in range(len(points)-1):
        x0,y0=points[i]; x1,y1=points[i+1]
        for x in range(round(x0),round(x1),2):
            y=y0+(y1-y0)*(x-x0)/(x1-x0)
            if bottom-y<2:continue
            off=random.uniform(0,2);h=random.uniform(.35,.95)*(bottom-y)
            line([(x,y+off),(x-1,y+h*.35),(x-strength,y+h)],'#44625b',.5)
coast([(0,91),(24,89),(39,85),(56,87),(80,81),(93,83),(115,76),(127,77),(139,73),(161,79),(180,80),(193,84),(210,84),(218,88),(238,87),(243,90)],94,'#d1d2be',3)
coast([(211,104),(221,101),(231,100),(249,95),(266,93),(272,90),(283,89),(300,82),(315,84),(325,79),(337,78),(343,75),(355,77),(366,74),(378,78),(388,77),(397,80),(414,78),(430,82),(449,80)],111,'#c4c4a9',4)
# White tower with masonry courses, cornices, two stone bands, lantern and gallery.
poly([(326,76),(330,27),(341,27),(347,76),(343,79),(329,79)],cream,ink,1.4)
for y in range(32,76,3):
    l=330-(y-27)*.085;r=341+(y-27)*.12
    line([(l,y),(r,y+1)],'#6c8076',.38)
    line([(r-2,y-1),(r-2,y+2)],ink,.45)
for y in [42,59]:
    l=330-(y-27)*.085;r=341+(y-27)*.12
    poly([(l,y),(r,y+.6),(r+.65,y+6),(l-.45,y+5.2)],rust,ink,.52)
poly([(328,28),(326.5,24),(344.5,24),(342,28)],cream,ink,1)
poly([(329.5,23.5),(329.5,15.5),(341.7,15.5),(341.7,23.5)],'#dcc593',ink,.8)
for x in (331.5,335.5,339.5):line([(x,16),(x,23)],ink,.65)
poly([(327,15.5),(335.6,10.3),(344,15.5)],ink)
line([(335.7,10.4),(335.7,6.1)],ink,.8);oval([334.7,5.5,336.7,7.3],ink)
for x in range(326,346,4):line([(x,23.5),(x,20.6)],ink,.65)
line([(325.7,20.6),(345,20.6)],ink,.7)
poly([(329,75),(328,71),(332.5,70),(332.5,76)],ink)
# Cottage, distant sailing boats and seabirds give a scale reference.
poly([(350,74),(350,66),(365,66),(365,74)],cream,ink)
poly([(347,66),(351,61),(365,61),(368,66)],ink)
for x in [354,360]:poly([(x,68),(x+1.8,68),(x+1.8,71),(x,71)],ink)
for x,y,size in [(171,101,1),(201,91,.65),(89,97,.43)]:
    line([(x,y),(x,y-21*size)],ink,.8)
    poly([(x-1,y-19*size),(x-1,y-2),(x-11*size,y-2)],cream,ink,.6)
    poly([(x+1,y-14*size),(x+1,y-2),(x+8*size,y-2)],cream,ink,.55)
    poly([(x-11*size,y),(x+10*size,y),(x+6*size,y+2*size),(x-7*size,y+2*size)],ink)
for x,y,k in [(194,37,1),(209,31,.72),(222,38,.56),(370,32,.75),(389,28,.42)]:
    line([(x-5*k,y-1*k),(x-2*k,y-.7*k),(x,y+1.8*k),(x+2*k,y-1*k),(x+5*k,y-2*k)],ink,.9)
save('headland.png',450,145)
# Sounding contours for the deep water that surrounds the playable board.
surface(640,510,'#234d50')
from PIL import ImageFont
for x in range(20,641,32):line([(x,0),(x,510)],'#31585a',.3)
for y in range(5,511,32):line([(0,y),(640,y)],'#31585a',.3)
for cx,cy,base in [(-25,100,1),(665,335,.9),(-60,580,1),(450,-235,.9)]:
    for band in range(5,47):
        r=band*9.0*base
        points=[]
        for n in range(361):
            t=n*math.pi/180
            a=r*(1+.12*math.sin(4*t+.2)+.045*math.cos(9*t+r*.005)+.04*math.sin(6*t+r*.007))
            points.append((cx+math.cos(t)*a,cy+math.sin(t)*a*.80))
        line(points,'#477072' if band%5==0 else '#365e60',1.0 if band%5==0 else .55)
save('sounding.png',640,510)
# Two distinct silhouettes with offset shadows and a printed anchor line.
for blue in (False,True):
    surface(64,64,(0,0,0,0))
    accent=ink if blue else '#b95134';white='#f1e6c9'
    oval([9,47,54,56],'#afaa90')
    oval([9,44,54,53],accent,ink,1.6)
    oval([9,41,54,50],white,ink,1.6)
    oval([14,40,49,47],accent,ink,1.2)
    if not blue:
        poly([(20,42),(25,22),(38,22),(43,42),(39,45),(24,45)],white,ink,1.5)
        poly([(22,32),(40,32),(41,37),(21,37)],accent,ink,.7)
        poly([(22,21),(41,21),(38,25),(25,25)],accent,ink,1.1)
        poly([(26,20),(26,13),(37,13),(37,20)],white,ink,1.25)
        line([(31.5,13),(31.5,20)],ink,1)
        poly([(23,13),(31.5,7),(40,13)],accent,ink,1.25)
        line([(31.5,7),(31.5,4.5)],ink,1.1)
    else:
        poly([(20,42),(23,31),(29,25),(34,25),(40,31),(44,42),(39,45),(24,45)],accent,ink,1.5)
        poly([(23,34),(40,34),(41,37),(22,37)],white,ink,.7)
        line([(29,26),(30,15),(33,15),(34,26)],ink,2)
        poly([(26,15),(31.5,7),(37,15)],accent,ink,1.3)
        oval([29,19,34,23],white,ink,.9)
    save('buoy.png' if blue else 'beacon.png',64,64)
