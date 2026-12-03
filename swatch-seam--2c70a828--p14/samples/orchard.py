"""Original Night Orchard relief-print artwork and registered silhouette stencil."""
from pathlib import Path
from math import sin,cos,pi
import random
import numpy as np
from PIL import Image, ImageDraw

SIZE=192
ROOT=Path(__file__).resolve().parent


def draw():
    rng=random.Random(12039)
    board=Image.new('RGB',(SIZE,SIZE),'#213f40')
    pen=ImageDraw.Draw(board)
    stencil=Image.new('L',board.size)
    mask=ImageDraw.Draw(stencil)
    for y in range(0,SIZE,4):
        for x in range(rng.randrange(-8,0),SIZE,rng.randrange(8,14)):
            pen.line((x,y,x+rng.randrange(1,6),y+1), fill=rng.choice(['#2a4946','#244340','#36514a']))
    stems=[(-3,22,.4), (42,7,1.05),(95,-3,.63),(159,9,1.6),
           (12,74,.8),(66,62,-.2),(131,58,.92),(186,65,.48),
           (-6,123,1.45),(48,121,.5),(109,112,.13),(166,122,.96),
           (2,175,.12),(73,171,.7),(130,175,-.2),(189,180,1.8)]
    for index,(cx,cy,angle) in enumerate(stems):
        def pt(x,y):
            return (round(cx+x*cos(angle)-y*sin(angle)),round(cy+x*sin(angle)+y*cos(angle)))
        def path(points,fill,width=1,protect=True):
            coords=[pt(*p) for p in points]
            pen.line(coords,fill=fill,width=width)
            if protect:
                mask.line(coords,fill=255,width=width)
        def shape(points,fill):
            coords=[pt(*p) for p in points]
            pen.polygon(coords,fill=fill)
            mask.polygon(coords,fill=255)
        # Two leaves and a spray of five petals cut around a pale seed eye.
        stem=[(-19,19),(-13,14),(-8,8),(-3,1),(0,-3)]
        path(stem,'#b9b487',2)
        for root,sign in [((-11,12),-1),((-5,4),1)]:
            dx,dy=root
            shape([(dx,dy),(dx+sign*4,dy-7),(dx+sign*12,dy-11),
                   (dx+sign*10,dy-3),(dx+sign*4,dy+1)],'#788e77')
            path([(dx,dy),(dx+sign*7,dy-6)],'#c0bd8e',1,False)
        colors=['#d88862','#e4ab78','#c96b50','#d29862','#df855f']
        for i in range(5):
            direction=2*pi*i/5-.15
            length=rng.uniform(7.0,12)
            pts=[]
            for t in range(19):
                a=t*2*pi/19
                u=length*.56+cos(a)*length*.54
                v=sin(a)*3.8
                pts.append((u*cos(direction)-v*sin(direction),-3+u*sin(direction)+v*cos(direction)))
            shape(pts,colors[(i+index)%5])
            path([(2*cos(direction),-3+2*sin(direction)),
                  (length*.86*cos(direction),-3+length*.86*sin(direction))],'#985a49',1,False)
        center=pt(0,-3)
        x,y=center
        pen.ellipse((x-3,y-3,x+2,y+2),fill='#ead8a2')
        pen.point((x-1,y-1),fill='#5c5649')
    noise=np.random.default_rng(291).integers(-4,5,(SIZE,SIZE,1))
    art=Image.fromarray(np.clip(np.asarray(board)+noise,0,255).astype('uint8'))
    return art,stencil


if __name__=='__main__':
    image,mask=draw()
    image.save(ROOT/'orchard.png')
    mask.save(ROOT/'orchard-mask.png')
