"""Render 12 original linocut-inspired film shots and their six exposure loops.
Requires Pillow and NumPy only. All geometry, blocking and texture are local."""
from pathlib import Path
import math
import random
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1] / "assets"
W,H=840,386
INK='#172b2b'
CREAM='#f0dcad'
COPPER='#d28157'
MOSS='#72988a'

class Plate:
    def __init__(self,bg,seed):
        self.im=Image.new('RGB',(W,H),bg)
        self.d=ImageDraw.Draw(self.im)
        self.r=random.Random(seed)
    def poly(self,p,c): self.d.polygon(p,fill=c)
    def line(self,p,c,w=2): self.d.line(p,fill=c,width=w,joint='curve')
    def box(self,x,y,X,Y,c): self.d.rectangle((x,y,X,Y),fill=c)
    def oval(self,x,y,X,Y,c): self.d.ellipse((x,y,X,Y),fill=c)
    def ring(self,x,y,r,c,w=2): self.d.ellipse((x-r,y-r,x+r,y+r),outline=c,width=w)
    def cut(self,x,y,X,Y,n,color):
        for k in range(n):
            u,v=self.r.randint(x,X),self.r.randint(y,Y)
            self.line([(u,v),(u+self.r.randint(2,16),v-2)],color)
    def sack(self,x,y,s):
        p=lambda pts:[(x+a*s,y+b*s) for a,b in pts]
        self.poly(p([(-14,0),(15,0),(23,-7),(17,-29),(7,-39),(12,-49),(-13,-50),(-8,-37),(-20,-19),(-23,-6)]),COPPER)
        self.line(p([(-9,-37),(9,-41),(-9,-41),(10,-36)]),CREAM,max(2,int(2*s)))
        for a in [-11,-3,5]: self.line(p([(a,-28),(a-4,-13),(a-5,-5)]),'#965746',max(1,int(s)))
    def human(self,x,y,s,flip=1,arm=0,coat=INK):
        p=lambda a,b:(x+a*s*flip,y+b*s)
        def polygon(pts,c):self.poly([p(*v) for v in pts],c)
        def line(pts,c,w):self.line([p(*v) for v in pts],c,max(1,int(w*s)))
        polygon([(-9,-42),(4,-42),(9,-6),(4,-2),(0,-30),(-4,-4),(-13,-1)],coat)
        line([(-12,-3),(-18,-2)],coat,4);line([(6,-3),(13,-2)],coat,4)
        polygon([(-11,-69),(2,-71),(9,-61),(11,-35),(-14,-36),(-11,-54)],coat)
        polygon([(-7,-83),(4,-86),(9,-80),(10,-76),(7,-73),(4,-67),(-5,-69),(-8,-76)],coat)
        line([(-12,-80),(11,-82)],coat,4);polygon([(-8,-82),(-7,-88),(2,-90),(7,-83)],coat)
        line([(5,-64),(11,-53-arm*5),(20,-50-arm*14)],coat,5)
        line([(-9,-61),(-16,-48),(-13,-38)],coat,4)
        line([(-6,-65),(-6,-46)],'#809283',1)
    def grain(self,seed):
        a=np.array(self.im,dtype=np.int16)
        rng=np.random.default_rng(seed)
        noise=rng.normal(0,4.3,(H,W,1)).astype(np.int16)
        y,x=np.ogrid[:H,:W]
        edge=((x-W/2)/(W*.73))**2+((y-H/2)/(H*.88))**2
        return Image.fromarray(np.clip(a+noise-np.maximum(0,edge-.45)[:,:,None]*21,0,255).astype('uint8'))

def sky(p,colors,stars=False):
    top,base=colors
    import PIL.ImageColor as IC
    a,b=np.array(IC.getrgb(top)),np.array(IC.getrgb(base))
    for y in range(245):
        t=(y/245)**.9
        p.line([(0,y),(840,y)],tuple((a*(1-t)+b*t).astype(int)),1)
    for k in range(105):
        x,y=p.r.randrange(840),p.r.randrange(10,224)
        p.line([(x,y),(x+p.r.randrange(4,69),y)],base,1)
    if stars:
        for k in range(60):
            x,y=p.r.randrange(840),p.r.randrange(8,175)
            p.oval(x,y,x+1,y+1,CREAM)

def coast(n,t):
    p=Plate('#72978a',80)
    sky(p,('#496f70','#c1c3a1'))
    p.oval(566,23,662,119,'#e9be86')
    for y in range(43,117,9):
        p.line([(555+(y%8),y),(641+(y%11),y)],'#bdab89',1)
    for k in range(7):
        x=42+38*k;y=55+int(12*math.sin(k))
        p.line([(x,y+4),(x+5,y),(x+10,y+2),(x+15,y-2),(x+19,y-1)],'#465e57',2)
    for j in range(3):
        y=178+j*15;color=['#97aa93','#819a89','#6c8b7c'][j]
        pts=[(x,y+int(17*math.sin(x/(63+j*14)+j)+8*math.cos(x/33))) for x in range(-8,861,12)]
        p.poly(pts+[(860,245),(0,245)],color)
    p.box(0,219,840,386,'#5c8279')
    for k in range(410):
        x=p.r.randrange(-30,845);y=p.r.randrange(220,385)
        start=x+(t*2 if k%5==0 else 0)
        p.line([(start,y),(start+p.r.randrange(3,42),y-1)],p.r.choice(['#829f89','#aec1a0','#456f6a','#759383']),1+(y>313 and k%3==0))
    # Dark rocky island cut into the sea; a keeper's house and tall striped tower.
    p.poly([(-9,213),(39,195),(87,200),(112,190),(146,196),(187,183),(251,187),(280,205),(336,207),(375,220),(310,224),(0,225)],'#314e48')
    p.poly([(49,198),(48,168),(71,151),(95,168),(94,198)],'#315049')
    p.poly([(30,171),(68,150),(94,169)],'#253c38')
    p.box(64,175,71,188,'#c7bc8e')
    x=194
    p.poly([(x-29,192),(x-12,69),(x+10,69),(x+25,193)],'#ddcfaa')
    p.poly([(x+5,70),(x+11,69),(x+25,193),(x+10,193)],'#8d9a87')
    p.poly([(x-18,113),(x+15,105),(x+19,138),(x-23,146)],'#ad644c')
    for y in range(153,187,4): p.line([(x+7,y),(x+18,y-2)],'#879581',1)
    p.box(x-7,164,x+2,187,'#354e47')
    p.box(x-15,54,x+13,72,INK);p.box(x-15,35,x+13,53,INK)
    for y in [38,57]: p.box(x-9,y,x+6,y+9,'#edbf77' if n>0 else '#7e9990')
    for y in [51,71]: p.box(x-22,y,x+20,y+3,'#253f39')
    p.poly([(x-23,34),(x,19),(x+22,34)],'#9d5b49');p.line([(x,19),(x,11)],INK,2)
    if n==1:
        for y in [40,60]:
            p.line([(x+16,y+2),(x+154,y-3-int(t))],'#e9c286',2)
    # Perspective boards and pilings.
    p.poly([(0,251),(292,239),(370,249),(0,284)],'#b99d72')
    for x in range(0,355,16): p.line([(x,251-int(x*.04)),(x-24,284-int(x*.09))],'#605e4b',2)
    p.poly([(0,282),(370,248),(367,258),(0,300)],'#354c44')
    for x in [25,120,219,315]:
        y=280-x*.09;p.poly([(x-4,y),(x+5,y),(x+5,y+42),(x-4,y+39)],'#334b43')
    p.line([(24,313),(306,263)],'#546453',5)
    if n:
        for j in [0,3,6]:
            p.d.ellipse((332+j,244+j*.20,355-j,250-j*.28),outline='#dec49a',width=2)
    else:
        p.line([(338,248),(351,258),(369,265)],'#dbc298',2)
    def boat(x,y):
        p.poly([(x-64,y),(x+67,y-2),(x+41,y+21),(x-41,y+21)],'#263e3d')
        p.line([(x-62,y),(x+67,y-2)],'#d2b287',4)
        p.line([(x-38,y+17),(x+42,y+17)],'#a77456',3)
        p.line([(x-20,y-2),(x-20,y-52)],'#3c4d44',3)
        p.poly([(x-20,y-51),(x-20,y-36),(x+3,y-42)],'#bb775b')
    bx=[360,421,535,653][n]+(t*10 if n in (1,2) else 0);by=[264,278,273,261][n]
    boat(bx,by)
    if n<3:
        p.human(283,244,0.92,1,1 if n>0 else 0)
    if n<2:p.sack(307,245-t*1.5,.66)
    if n==2:p.sack(bx+16,by-3,1.15)
    if n==3:
        p.poly([(601,284),(750,230),(840,225),(840,300),(592,310)],'#9b9676')
        p.line([(600,289),(840,238)],'#314b42',12)
        p.human(731,261,1.1,-1,1);p.sack(700,230-t*2,1.17)
    return p

def roof(n,t):
    p=Plate('#b29d82',71)
    sky(p,('#8f7775','#e3b499'))
    p.oval(443,37,505,99,'#ebc59b')
    for x in range(0,850,56):
        y=147+p.r.randrange(35)
        p.box(x,y,x+51,262,'#a78c7d');p.line([(x-2,y),(x+53,y)],'#7e7870',4)
        for a in range(x+6,x+45,14):
            for b in range(y+9,248,20):p.box(a,b,a+6,b+8,'#887e72')
    for x,y,w,h in [(0,193,173,200),(132,224,107,165),(622,179,222,208),(540,230,102,159)]:
        p.box(x,y,x+w,y+h,'#785e54')
        for j in range(y+11,387,12):
            p.line([(x,j),(x+w,j)],'#826c59',1)
            for i in range(x+(j%19),x+w,33):p.line([(i,j),(i,j+9)],'#917663',1)
        p.box(x-8,y-4,x+w+7,y+3,'#414b43')
        for a in range(x+14,x+w-15,37):
            for b in range(y+16,368,42):
                p.box(a,b,a+20,b+27,'#333e3d');p.line([(a+10,b),(a+10,b+27)],'#b49b7c',2)
                p.line([(a,b+11),(a+20,b+11)],'#b49b7c',2)
    p.poly([(0,238),(225,223),(292,242),(0,270)],'#c1a27d')
    p.line([(0,271),(292,244)],'#374a43',10)
    p.poly([(576,206),(840,195),(840,227),(579,228)],'#c8a786')
    p.line([(579,229),(840,220)],'#414e45',8)
    # A hinged pair of shutters opens below the signal mast.
    p.box(636,235,666,263,'#243f3b')
    if n:
        p.poly([(635,234),(623,230),(623,262),(635,263)],'#ab9068')
        p.poly([(667,234),(678,230),(678,262),(667,263)],'#ab9068')
    else:
        p.box(636,235,650,263,'#b09b74');p.box(652,235,666,263,'#b09b74')
        for y in range(239,260,5):p.line([(638,y),(664,y)],'#736b58',1)
    p.human(188,231,.97,1,1);p.human(675,209,.8,-1,1)
    p.line([(225,238),(225,115)],'#49564b',6);p.line([(645,206),(645,87)],'#49564b',5)
    p.line([(225,130),(412,152),(646,109)],'#424e44',3)
    p.ring(225,142,14,INK,4)
    if n>=1:
        y=93+(27+t*6 if n==3 else 9-t*3)+int(math.sin(t)*2)
        p.poly([(647,y),(697,y+4),(696,y+48),(647,y+45)],'#d8ae62')
        p.line([(652,y+6),(690,y+10),(690,y+39),(652,y+36),(652,y+6)],'#95724b',2)
    x=[242+int(t*2),258,380+int(t*19),249-int(t*5)][n];by=int(130+(1-abs((x-412)/187))*22)+30
    p.line([(x,by-30),(x-18,by),(x+18,by),(x,by-30)],'#555745',2)
    if n==2:
        p.poly([(x-11,by+2),(x-10,by-22),(x+10,by-20),(x+10,by+1)],CREAM)
        p.line([(x-8,by-18),(x+6,by-15)],'#6b7162',2)
    if n==3:
        p.box(x-13,by-13,x+10,by+3,'#cd995f');p.line([(x-15,by-15),(x-15,by+3)],INK,4)
        p.line([(x+11,by-15),(x+11,by+3)],INK,4)
        for d in range(-10,8,3):p.line([(x+d,by-13),(x+d+1,by+1)],'#806849',1)
    p.poly([(x-20,by),(x+22,by),(x+16,by+21),(x-15,by+21)],'#865f40')
    for j in [4,10,16]:p.line([(x-17,by+j),(x+17,by+j)],'#d3a770',2)
    p.ring(164,202,4,'#d7bd8c');p.ring(171,202,4,'#d7bd8c')
    p.line([(164,206),(171,215)],'#dac29b',2);p.line([(171,206),(164,215)],'#dac29b',2)
    return p

def moon(n,t):
    p=Plate('#273f42',105)
    sky(p,('#263e47','#688177'),True)
    p.box(0,236,840,384,'#5a6254')
    # Cut-paper skyline, seen through the proscenium.
    for j in range(2):
        points=[(x,226-j*14+int(22*math.sin(x/70+j))) for x in range(0,861,20)]
        p.poly(points+[(860,289),(0,289)],['#7c8e75','#435f57'][j])
    for x in range(-21,860,41):
        p.line([(x,384),(355+(x-355)*.68,267)],'#92866a',2)
    for y in [281,303,332,365]:p.line([(0,y),(840,y)],'#4c574e',2)
    p.human(265,289,1.08,1,1 if n else 0)
    p.line([(262,206),(245,111),(245,46)],'#ad9b77',2)
    if n==3:
        p.oval(454,102,560,208,'#d49b5b')
        for j in range(18):
            angle=j*math.pi/9
            p.line([(507+59*math.cos(angle),155+59*math.sin(angle)),(507+78*math.cos(angle),155+78*math.sin(angle))],'#debf84',3)
    mx,my=[(447,225-int(t*3)),(451,155-int(t*9)),(459,167),(455,56-int(t*6))][n]
    # Crescent polygon with asymmetric inner arc, rotated as the left rope slackens.
    swing=(-.34-.065*math.sin(t)) if n==2 else -.08
    def local(x,y):
        return (mx+x*math.cos(swing)-y*math.sin(swing),my+x*math.sin(swing)+y*math.cos(swing))
    pts=[]
    for i in range(91):
        a=(26+i*128/90)*math.pi/180
        pts.append(local(82*math.cos(a),-32+93*math.sin(a)))
    for i in range(91):
        a=(154-i*128/90)*math.pi/180
        pts.append(local(82*math.cos(a),-18+47*math.sin(a)))
    p.poly(pts,'#efcf8e')
    p.line(pts[:91], '#ae8354',4)
    for i in range(15,80,4):
        x,y=pts[i];p.line([(x-3,y-3),(x+1,y-8)],'#c69662',2)
    for side in [-1,1]:
        x,y=local(68*side,13);p.ring(x,y,4,'#484e43',2)
        if n==2 and side==-1: p.line([(x,y),(x-23,y+27),(x-63,y+30),(285,266)],'#cfb88e',2)
        else:p.line([(x,y-3),(x+3,31)],'#d7c69c',2)
    for side in [0,1]:
        def P(x,y):return (840-x if side else x,y)
        p.poly([P(0,0),P(185,0),P(173,55),P(142,111),P(96,183),P(114,293),P(0,324)],'#8d5045')
        for x in range(6,176,17):
            p.line([P(x,1),P(x*.76,90),P(x*.5,177),P(x*.62,300-min(24,x*.07))], '#673f37',max(2,int(x/35)))
        p.line([P(5,191),P(99,174)],'#c7a063',5)
    p.box(0,0,840,17,'#523e36')
    for x in range(0,851,55):
        p.d.pieslice((x-10,-27,x+65,40),0,180,fill='#9c6047')
    for x in [89,151,203,622,692,755]:
        p.oval(x-14,345,x+14,372,INK);p.poly([(x-24,385),(x-17,368),(x+16,368),(x+24,385)],INK)
    return p

def main():
    ROOT.mkdir(exist_ok=True)
    for reel,draw in [('harbour',coast),('roof',roof),('moon',moon)]:
        for n in range(4):
            imgs=[draw(n,t).grain(404+n) for t in [0,1,2,3,2,1]]
            name=ROOT/f'{reel}-{n+1}'
            imgs[0].save(name.with_suffix('.webp'),quality=86,method=5)
            subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                        '-s',f'{W}x{H}','-r','4','-i','-','-an','-c:v','libvpx-vp9',
                        '-threads','1','-deadline','realtime','-cpu-used','6','-crf','32','-b:v','0',
                        '-pix_fmt','yuv420p',str(name.with_suffix('.webm'))],
                        input=b''.join(im.tobytes() for im in imgs),check=True)
if __name__=='__main__':main()
