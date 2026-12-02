"""Render our original pea engraving. Only Python/Pillow are needed to regenerate."""
from PIL import Image, ImageDraw
from math import sin, cos, pi, hypot
from pathlib import Path
import random
rng=random.Random(29)
W,H,S=360,245,3
im=Image.new('RGBA',(W*S,H*S)); d=ImageDraw.Draw(im)
ink='#344938'; dark='#263d30'; pale='#c2ca98'; cream='#ebe7c8'
def points(pts): return [(round(x*S),round(y*S)) for x,y in pts]
def line(pts, color=ink, width=1): d.line(points(pts),fill=color,width=max(1,round(width*S)),joint='curve')
def curve(a,b,c,e,n=45):
    return [((1-t)**3*a[0]+3*t*(1-t)**2*b[0]+3*t*t*(1-t)*c[0]+t**3*e[0],
      (1-t)**3*a[1]+3*t*(1-t)**2*b[1]+3*t*t*(1-t)*c[1]+t**3*e[1]) for t in [i/n for i in range(n+1)]]
def stem(a,b,c,e,w):
    p=curve(a,b,c,e); line(p,dark,w); line([(x-0.4,y-.5) for x,y in p],pale,max(.6,w*.32))
def leaf(a,b,wide,bend):
    dx,dy=b[0]-a[0],b[1]-a[1]; l=hypot(dx,dy); nx,ny=-dy/l,dx/l
    def pos(t,off=0):
        shift=bend*sin(pi*t)+off
        return a[0]+dx*t+nx*shift,a[1]+dy*t+ny*shift
    def radius(t): return (sin(pi*t)**.8)*(1.15-.3*t)*wide
    upper=[pos(i/40,radius(i/40)) for i in range(41)]
    lower=[pos(i/40,-radius(i/40)) for i in range(41)]
    d.polygon(points(upper+lower[::-1]),fill=pale); line(upper,dark,1.2);line(lower,dark,1.2)
    line([pos(i/30) for i in range(31)],dark,1.15)
    for side in [-1,1]:
        for j in range(3,26):
            t=j/30; u=min(.985,t+.17)
            line(curve(pos(t),pos(t+.03,side*radius(t)*.2),pos(u,side*radius(u)*.62),pos(u,side*radius(u)*.88),12),ink,.45)
def pod(a,b,w,bend):
    dx,dy=b[0]-a[0],b[1]-a[1]; l=hypot(dx,dy); nx,ny=-dy/l,dx/l
    def p(t,off): return (a[0]+dx*t+nx*(bend*sin(pi*t)+off),a[1]+dy*t+ny*(bend*sin(pi*t)+off))
    def rad(t): return (sin(pi*t)**.65)*w*(1+0.10*sin(8*pi*t))
    u=[p(i/80,rad(i/80)) for i in range(81)]; v=[p(i/80,-rad(i/80)) for i in range(81)]
    d.polygon(points(u+v[::-1]),fill='#a5af73');line(u,dark,1.4);line(v,dark,1.6)
    for k in [-.77,.7,.86]:
        line([p(i/50,k*rad(i/50)) for i in range(51)],ink,.7)
    for i in range(6,94):
        t=i/100
        if i%2==0: line([p(t,-rad(t)*.67),p(t+.01,-rad(t)*rng.uniform(.05,.48))],ink,.5)
    for t in [.23,.42,.61,.79]:
        line([p(t+(.05*cos(z*pi/18)),.3*w+sin(z*pi/18)*.28*w) for z in range(19)],cream,.9)
# Branches and curling tendrils
stem((86,225),(138,189),(162,94),(260,22),3.8)
for a,b,c,e,w in [
((121,185),(110,165),(99,144),(78,134),2.5),((146,149),(160,145),(185,152),(220,158),2.8),
((163,120),(146,100),(142,88),(130,73),2.4),((184,94),(199,89),(230,101),(243,104),2),
((211,68),(207,52),(198,45),(196,36),1.7),((226,56),(259,55),(268,66),(274,62),1.2),
((224,58),(234,61),(241,76),(245,84),1.6),((152,141),(169,138),(180,137),(189,130),1.9)]:
    stem(a,b,c,e,w)
for a,b,w,k in [((107,157),(47,133),14,-4),((107,157),(98,108),13,4),((130,73),(91,59),12,-4),
((139,85),(139,32),13,-2),((155,113),(120,98),11,1),((187,148),(223,123),12,4),
((217,157),(275,158),15,-3),((198,151),(233,182),13,3),((226,100),(274,91),13,-1),
((204,54),(177,32),10,-1),((242,38),(263,12),8,-2)]:
    leaf(a,b,w,k)
pod((188,130),(145,214),9,12);pod((245,84),(230,160),7,11)
line(curve((255,60),(280,71),(294,58),(289,53))+curve((289,53),(283,46),(277,57),(285,58)),ink,1)
line(curve((127,179),(123,198),(109,204),(101,200))+curve((101,200),(95,195),(107,193),(103,198)),ink,1)
# Trim the plate to the hand-drawn illustration.
im=im.crop(im.getbbox())
im.resize((510,round(im.height*510/im.width)),Image.Resampling.LANCZOS).save(Path(__file__).with_name('pea.png'),optimize=True)
