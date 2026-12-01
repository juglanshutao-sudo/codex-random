"""Build the original harbor linocut from polygons, ellipses and seeded ink marks."""
from PIL import Image, ImageDraw
import math, random
from pathlib import Path
OUT=Path(__file__).resolve().parent
rng=random.Random(1934)
W,H=960,460
im=Image.new("RGB",(W,H),"#e6b883"); d=ImageDraw.Draw(im)
ink='#282422'; red='#a93b32'; dark='#6e2c2a'; amber='#e5a557'; paper='#f4d6a0'; rust='#c56844'
def poly(points,c): d.polygon(points,fill=c)
def line(points,c,w=1): d.line(points,fill=c,width=w)
def ellipse(box,c): d.ellipse(box,fill=c)
def rect(box,c): d.rectangle(box,fill=c)
def wave(y,amp,period,phase=0):
    return [(x,y+amp*math.sin(x/period+phase)) for x in range(0,W+3,3)]
# Painted cyclorama, sunburst and veiled clouds.
for y in range(320):
    t=y/320; col=tuple(round(a+(b-a)*t) for a,b in zip((204,119,81),(246,206,148)))
    line([(0,y),(W,y)],col)
sun=(612,172)
for j in range(15):
    a=-3+j*.19
    p=[sun]+[(sun[0]+1000*math.cos(k),sun[1]+1000*math.sin(k)) for k in [a,a+.084]]
    poly(p,'#dfa879')
ellipse((539,101,685,247),'#f6d797')
for j in range(22):
    y=114+j*5+rng.randint(-2,2);x=rng.randrange(475,704)
    line([(x,y),(x+rng.randrange(10,70),y)],'#d79469',1)
for i in range(130):
    x=rng.randrange(70,900);y=rng.randrange(56,253)
    if (x-612)**2+(y-172)**2>80**2: line([(x,y),(x+rng.randrange(3,31),y)],'#c98b69',1)
# Far hills, waterfront warehouses and the ferry’s double smokestack.
poly([(0,244),(98,231),(157,239),(245,214),(302,229),(382,201),(463,225),(531,210),(633,219),(698,193),(790,214),(840,199),(960,212),(960,300),(0,300)],'#ad7563')
for off in [0,680]:
    for i in range(8):
        x=off+i*40; y=rng.randint(211,239)
        poly([(x,258),(x,y),(x+13,y-8),(x+34,y),(x+34,258)],'#866354')
        for col in range(3):rect((x+5+col*8,y+5,x+7+col*8,y+10),'#d5a576')
rect((0,251,960,316),'#be8b6d')
for j in range(190):
    x=rng.randrange(20,940);y=rng.randrange(255,310)
    line([(x,y),(x+rng.randrange(5,52),y)],rng.choice(['#e5ba85','#906b59','#cc9974']),1)
# A riverboat in profile.
poly([(315,238),(345,246),(591,245),(638,233),(624,249),(592,257),(369,259),(333,251)],ink)
poly([(358,242),(361,221),(390,221),(397,207),(520,207),(534,221),(572,221),(585,242)],'#554439')
rect((383,225,552,239),'#e0ad77')
for x in range(391,550,13): rect((x,227,x+7,235),'#57483f')
rect((406,210,512,219),'#c69b71')
for x in range(412,509,12):rect((x,212,x+5,217),'#57483f')
for x in (435,477):
    poly([(x,207),(x+5,176),(x+16,176),(x+11,207)],ink)
    line([(x+3,181),(x+16,181)],'#b3533d',4)
    for j in range(12):
        cx=x+12+j*8;cy=166-j*2+5*math.sin(j*.7)
        line([(cx,cy),(cx+8+j,cy-3)],'#9f775f',1)
for x,top in [(355,175),(583,185)]:
    line([(x,242),(x,top)],ink,2);line([(x,top+5),(x+22,top+8),(x,top+14)],red,2)
    line([(x,top+10),(x-25,242)],'#5e5046');line([(x,top+16),(x+41,242)],'#5e5046')
# Pier rail and raked floorboards.
poly([(0,305),(221,293),(766,293),(960,305),(960,460),(0,460)],'#8c634d')
for j in range(7):
    yy=304+j*3+j*j*1.8
    line([(0,yy),(960,yy)],'#3e342c',2)
for k in range(-8,12):
    line([(480+k*46,297),(480+k*132,460)],'#5b4236',2)
for j in range(320):
    x=rng.randrange(W);y=rng.randrange(301,455)
    line([(x,y),(x+rng.randrange(4,35),y)],rng.choice(['#a97a55','#674b3b']),1)
# Framing wings in carved vermilion and black.
for flip in (False,True):
    def mirror(points): return [(W-x if flip else x,y) for x,y in points]
    def side(points,c):poly(mirror(points),c)
    def stroke(points,c,w=1):line(mirror(points),c,w)
    side([(0,0),(188,0),(172,49),(149,108),(121,172),(84,219),(91,243),(120,322),(119,371),(100,394),(81,379),(64,396),(43,381),(25,398),(0,390)],ink)
    side([(10,8),(174,0),(152,65),(128,119),(105,171),(73,219),(77,246),(103,325),(106,365),(92,382),(73,367),(57,383),(39,371),(15,389)],red)
    for j in range(8):
        x=12+j*19
        pts=[]
        for k in range(23):
            t=k/22;pts.append((x*(1-.62*t)+12*t+8*math.sin(t*2.7),t*221))
        stroke(pts,dark,7)
        stroke([(x+3,y) for x,y in pts], '#d26b4b',2)
        bx=10+j*7
        stroke([(bx+8,235),(bx+12+j,298),(bx+9+j*3,369)],dark,6)
    stroke([(9,225),(30,228),(53,223),(76,213)],amber,5)
    stroke([(56,224),(63,248),(72,264)],amber,2)
    side([(70,263),(75,258),(82,274),(72,276)],amber)
# Ragged valance, carved folds.
for k in range(5):
    x=k*205-30
    shape=[(x,-4),(x+217,-4)]+[(x+217-i,13+35*math.sin(i/217*math.pi)) for i in range(0,218,3)]
    poly(shape,ink)
    for j in range(3):
        pts=[(x+i,8+j*6+(23-j*2)*math.sin(i/217*math.pi)) for i in range(0,218,3)]
        line(pts,[red,'#b95a43','#d19663'][j],3-j//2)
# Fixed grain gives all flat inks a common paper.
pix=im.load()
for j in range(58000):
    x=rng.randrange(W);y=rng.randrange(H);v=pix[x,y];n=rng.choice([-13,-8,10,15])
    pix[x,y]=tuple(max(0,min(255,t+n)) for t in v)
im.save(OUT/'harbor.webp',quality=88,method=6)

def sprite(name,draw_it):
    global im,d
    im=Image.new('RGBA',(180,205),(0,0,0,0));d=ImageDraw.Draw(im)
    draw_it(); im.save(OUT/(name+'.png'),optimize=True)
def actor():
    # Profile, hair bun, coat lapels and a letter held at the rail.
    poly([(79,44),(100,44),(101,61),(115,70),(105,117),(119,143),(105,147),(108,180),(120,188),(121,192),(102,193),(96,181),(88,151),(83,153),(77,183),(66,194),(51,194),(52,189),(63,181),(67,148),(57,144),(67,111),(65,80),(71,65),(82,59)],ink)
    ellipse((74,18,103,52),ink);ellipse((66,24,84,43),ink)
    poly([(82,27),(100,27),(101,36),(108,42),(101,45),(98,53),(88,49)],'#d4a071')
    poly([(70,70),(81,63),(92,70),(86,105),(69,132),(59,139)],'#ba4938')
    poly([(96,64),(108,67),(126,88),(143,83),(147,90),(125,100),(98,86)],ink)
    poly([(137,81),(156,70),(164,82),(146,93)],paper)
    line([(143,81),(151,84),(159,76)],'#8d6554',2)
    for x in (65,69,73):line([(x,134),(x+12,106)],'#db7750',1)
    line([(79,66),(88,79),(83,91)],'#e2ad76',2)
def chair():
    for z in [[(39,59),(46,56),(60,137),(55,187),(48,188),(51,138)],[(112,111),(121,113),(136,174),(129,176)],[(86,132),(96,129),(93,189),(84,192)]]:poly(z,ink)
    poly([(32,52),(75,42),(83,52),(94,124),(83,129),(71,61),(42,67),(50,122),(42,125)],ink)
    poly([(37,54),(74,46),(77,53),(40,63)],amber)
    for j in range(3):line([(49+j*8,69-j*2),(56+j*9,111-j*2)],'#684735',4)
    poly([(43,119),(82,110),(121,119),(123,127),(88,140),(46,132)],ink)
    poly([(47,119),(84,112),(118,119),(86,131)],'#dda457')
    line([(88,139),(91,185)],'#b57e4d',2)
def yu():
    actor()
    # The touring understudy wears a teal dock coat and a peaked ferry cap.
    poly([(66,77),(73,65),(83,62),(92,70),(87,104),(70,133),(59,139)],'#355b59')
    line([(78,69),(86,79),(82,89)],'#ebbc80',2)
    poly([(67,28),(72,18),(82,14),(97,15),(103,20),(107,26),(115,29),(100,31),(89,27),(78,29)],ink)
    line([(75,25),(94,22),(105,26)],'#a88962',2)
    poly([(95,62),(109,67),(121,82),(114,87)],'#426964')
sprite('actor',actor);sprite('chair',chair);sprite('yu',yu)
