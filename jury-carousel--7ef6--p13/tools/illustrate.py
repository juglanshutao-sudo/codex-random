"""Draw original spot-colour playbill engravings. Only needed to regenerate art."""
from PIL import Image, ImageDraw
import math, random
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'art'
S=3
ink='#192f32'; ivory='#f2dcb0'; gold='#c39d65'
def panel(w,h):
    global im,d
    im=Image.new('RGBA',(w*S,h*S)); d=ImageDraw.Draw(im)
def coords(points):return [(round(x*S),round(y*S)) for x,y in points]
def poly(points,c):d.polygon(coords(points),fill=c)
def line(points,c=ink,w=1):d.line(coords(points),fill=c,width=max(1,round(S*w)),joint='curve')
def oval(x,y,a,b,c,outline=None,w=1):
    d.ellipse((int(x*S),int(y*S),int(a*S),int(b*S)),fill=c,outline=outline,width=int(w*S))
def curve(pts,n=18):
    a,b,c,e=pts
    return [tuple((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*e[j] for j in (0,1)) for i in range(n+1) for t in [i/n]]
def save(name,size):im.resize(size,Image.Resampling.LANCZOS).save(OUT/name,optimize=True)
def portrait(i):
    panel(120,120); skin=['#edcba0','#ca9477','#d3aa78','#d4b692','#d9a28b'][i]
    paper=['#c99565','#88a59b','#cab275','#7f9e97','#c79082'][i]
    oval(0,0,120,120,paper)
    for x in range(-80,220,6):line([(x,0),(x-45,120)],'#dac6a2',.5)
    # Distinct faces share the engraved printer's silhouette.
    poly([(9,122),(17,101),(46,86),(46,75),(73,76),(76,86),(103,99),(114,122)],ink)
    poly([(47,72),(72,71),(71,84),(64,94),(58,99),(48,87)],skin)
    face=curve([(36,43),(36,17),(80,11),(86,44)])+curve([(86,44),(85,61),(80,79),(68,84)])+curve([(68,84),(54,90),(38,79),(35,58)])
    poly(face,skin);line(face+[face[0]],ink,1.3)
    oval(30,49,40,64,skin,ink);oval(82,49,90,62,skin,ink)
    for x in (47,72):
        line([(x-6,49),(x,47),(x+5,48)],ink,1.8)
        line([(x-5,54),(x,52),(x+5,53)],ink,1)
        oval(x,51,x+2.4,55.5,ink)
    line([(60,51),(58,62),(63,64)],ink,1.2)
    line(curve([(54,72),(58,73),(66,73),(69,70)]),ink,1.3)
    for k in range(5):line([(78-k,65+k),(81-k,61+k)],'#946e58',.6)
    if i==0: # severe angular bob and round spectacles
        poly([(30,63),(30,39),(36,26),(50,18),(71,19),(84,29),(89,40),(90,71),(82,69),(79,40),(66,31),(55,43),(36,48),(39,71)],ink)
        for x in (47,72):oval(x-9,46,x+9,62,None,ink,2)
        line([(56,52),(63,51)],ink,2); poly([(37,91),(50,86),(58,98),(54,112)],ivory)
        poly([(76,86),(85,91),(63,110),(59,99)],ivory)
        for j in range(5):line([(36+j*2,37),(51+j,22)],gold,.7)
    elif i==1: # wide beret, flowing moustache and striped scarf
        poly(curve([(22,40),(22,24),(44,14),(62,14)])+curve([(62,14),(77,14),(102,25),(93,36)])+[(74,39),(40,47)],ink)
        line([(34,40),(75,30),(89,29)],gold,1)
        poly(curve([(44,70),(53,70),(54,62),(61,67)])+curve([(61,67),(68,63),(71,70),(80,67)])+[(73,74),(63,72),(59,70),(53,75)],ink)
        poly([(43,87),(53,91),(73,83),(83,90),(58,102),(70,119),(55,121),(42,99)],'#be7757')
        for j in range(3):line([(46+j*5,90),(54+j*4,98)],ivory,1)
    elif i==2: # headwrap, coil and broad work collar
        oval(23,22,52,48,ink); poly(curve([(31,42),(29,12),(80,11),(86,36)])+[(83,49),(76,41),(61,36),(40,50),(32,54)],ink)
        for k in range(5):line(curve([(31+k*3,39),(41,25),(59,20+k*2),(75+k,19+k*3)]),gold,1)
        oval(32,57,37,68,None,ivory,1.6)
        poly([(32,94),(45,85),(57,98),(52,109)],ivory);poly([(75,84),(86,89),(65,109),(60,98)],ivory)
    elif i==3: # tall hair, pointed beard, formal bow
        poly([(31,48),(30,37),(35,27),(47,25),(51,15),(65,20),(73,15),(83,24),(88,38),(84,50),(78,32),(66,30),(56,35),(40,37)],ink)
        poly([(37,59),(49,70),(58,67),(64,66),(70,70),(83,59),(80,73),(69,86),(60,91),(48,80)],ink)
        line([(55,72),(62,71),(68,72)],ivory,1)
        poly([(42,88),(60,93),(76,85),(68,110),(60,120)],ivory)
        poly([(45,89),(60,94),(71,88),(70,99),(60,96),(49,103)],'#a96148')
    else: # braided bun, pearls, dancer's neckline
        oval(68,8,94,35,ink)
        poly(curve([(30,49),(28,14),(74,10),(84,33)])+[(87,52),(79,45),(69,36),(61,29),(50,38),(38,45),(34,58)],ink)
        for j in range(4):line(curve([(34+j*2,40),(45,27),(56,25),(63,20+j)]),gold,.8)
        for x in (34,86):oval(x-1,58,x+2,69,ivory,ink,.7)
        poly([(39,89),(49,85),(59,94),(72,83),(82,87),(65,104),(57,108)],skin)
        for j in range(8):
            x=43+j*4.7;y=90+7*math.sin(j*math.pi/7);oval(x,y,x+2.5,y+2.5,ivory)
    for j in range(4):line([(15+j*4,116),(29+j*4,99)],'#7d8472',.7)
    # Circular crop removes strokes outside the cameo.
    mask=Image.new('L',im.size);ImageDraw.Draw(mask).ellipse((0,0,120*S-1,120*S-1),fill=255);im.putalpha(mask)
    save(f'juror-{i}.png',(200,200))
def seal():
    panel(180,130)
    for side,(dx,dy,rot,color) in enumerate([(42,14,-16,'#b49768'),(83,32,17,'#e6d2a8')]):
        def transform(p):
            x,y=p;x-=25;y-=38;r=math.radians(rot)
            return (dx+25+x*math.cos(r)-y*math.sin(r),dy+38+x*math.sin(r)+y*math.cos(r))
        def shape(points,col):poly(list(map(transform,points)),col)
        def stroke(points,col=ink,w=1):line(list(map(transform,points)),col,w)
        points=curve([(0,5),(15,12),(35,15),(57,3)])+curve([(57,3),(61,32),(51,62),(31,78)])+curve([(31,78),(12,77),(0,55),(0,5)])
        shape(points,color);stroke(points+[points[0]],ink,2)
        for x in (14,39):
            shape(curve([(x-9,30),(x-3,23),(x+2,23),(x+8,26)])+[(x+5,31),(x,34)],ink)
        stroke([(27,30),(24,44),(31,46)],ink,2)
        if side:shape(curve([(13,52),(20,57),(34,59),(45,49)])+curve([(45,49),(38,68),(22,69),(13,52)]),ink)
        else:shape(curve([(14,60),(23,49),(36,49),(44,58)])+[(30,55)],ink)
        for j in range(5):stroke([(5+j*2,39+j*2),(9+j,50+j*2)],ink,.7)
    save('masks.png',(360,260))
for i in range(5):portrait(i)
seal()
