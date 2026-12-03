"""Hand-register the morning and evening inks to the two stock papers (in mm)."""
from PIL import Image,ImageDraw
import numpy as np

def registered_light(im,stock,scale):
    warm=stock=='A'
    d=ImageDraw.Draw(im); s=scale
    rng=np.random.default_rng(20217 if warm else 71835)
    def line(points,color,weight):
        d.line([(round(x*s),round(y*s)) for x,y in points],fill=color,width=max(1,round(weight*s)),joint='curve')
    def poly(points,color):
        d.polygon([(round(x*s),round(y*s)) for x,y in points],fill=color)
    def oval(x,y,rx,ry,color):
        d.ellipse((round((x-rx)*s),round((y-ry)*s),round((x+rx)*s),round((y+ry)*s)),fill=color)
    # One stock carries the waxing moon in copper-and-gold, the other a vermilion sun.
    # Both are laid down before cutting; their pigments stay on the original papers.
    left,top=27,10
    radius=15;n=2*radius*s+1
    yy,xx=np.mgrid[0:n,0:n]/s-radius
    body=(xx*xx+yy*yy<=radius*radius)
    crop=np.asarray(im.crop((left*s,top*s,left*s+n,top*s+n))).astype(float)
    # Preserve small-scale print grain of the stock inside the plate.
    grain=(crop[:,:,1]-np.median(crop[:,:,1]))*.25+rng.normal(0,2.1,xx.shape)
    if warm:
        shadow=(xx+4.6)**2+(yy+2.5)**2 < 14.35**2
        copper=(np.array([116,70,72])+np.clip((yy+9)/22,0,1)[:,:,None]*[29,13,3])
        gilt=(np.array([249,206,124])+np.clip((xx-yy+24)/48,0,1)[:,:,None]*[6,23,32])
        pigments=np.where(shadow[:,:,None],copper,gilt)
    else:
        turn=np.clip((yy+14)/27,0,1)[:,:,None]
        pigments=np.array([176,73,54])+turn*[62,65,21]
        # Broken copperplate lines thicken toward the foot of the orb.
        rib=(np.mod(yy+.17*np.sin(xx*.54)+.09*np.cos(xx*.93),1.56)<(.06+.20*turn[:,:,0]))&(yy>-3.3)
        pigments[rib]=np.array([142,74,64])+turn[rib]*[27,12,5]
    crop[body]=np.clip((pigments+grain[:,:,None])[body],0,255)
    im.paste(Image.fromarray(crop.astype('uint8')),(left*s,top*s))
    if warm:
        # Light caught in the open ferry window. Suspended from its upper contour.
        lamp_x=76.8
        line([(lamp_x,114.9),(lamp_x,117.1)],(94,62,53),.25)
        oval(lamp_x,118.7,1.26,1.57,(149,72,47))
        oval(lamp_x,118.5,.89,1.18,(255,232,150))
        line([(lamp_x-.75,117.1),(lamp_x+.75,117.1)],(97,60,50),.29)
        line([(lamp_x-.64,120.1),(lamp_x+.64,120.1)],(92,61,55),.26)
        # Two receding pools of windowlight on the copper water below the shore.
        for x0,y0,reach in [(96.8,95,15),(132.2,93,30)]:
            for j in range(int(reach*2.3)):
                t=rng.random();y=y0+t*reach
                x=x0+3.3*t+rng.normal(0,.8+3*t)
                ll=rng.uniform(.35,2.6)*(1+t)
                line([(x-ll,y+.12),(x,y),(x+ll*.43,y+.08)],(255,225,137),rng.uniform(.18,.42))
    else:
        # Evening stars are concentrated in the deep top of the other paper.
        for x,y,r in [(10,11,.29),(14,6.8,.22),(23,18,.34),(63,8.5,.3),(72,12.6,.2),(84,7.1,.42),
                      (87,9.1,.18),(104,14.3,.36),(115,9.2,.59),(118,11.4,.26),(139,7.6,.3),(148,23,.26)]:
            oval(x,y,r,r,(243,224,174))
            if r>.4:
                line([(x,y-1.2),(x,y+1.2)],(225,213,172),.15)
                line([(x-.83,y),(x+.83,y)],(225,213,172),.15)
        for x,y,sc in [(96.6,68.4,.65),(132.5,64.7,.85)]:
            def scaled(a,b):return x+a*sc,y+b*sc
            # Distinct warm panes under the cold roof, with a retained mullion.
            for p in [-4.7,-.7,3.3]:
                h=8.42-(p+5)*.18
                poly([scaled(p+.3,h+.2),scaled(p+2.9,h-.31),scaled(p+2.9,h+3.3),scaled(p+.3,h+3.8)],(255,200,98))
            line([scaled(-7.6,9.1),scaled(9.4,5.75)],(24,54,69),.3)
        # A broken shaft of cool silver struck by a low morning sun, widening toward us.
        for j in range(365):
            t=rng.random();y=97+79*t
            x=41.6-8*t+rng.normal(0,.95+4.2*t)
            width=rng.uniform(.38,1.6)*(1+1.9*t)
            if 120 < y < 139 and 19 < x < 64:
                continue
            tone=[(209,209,159),(165,191,164),(237,212,150)][int(rng.integers(3))]
            line([(x-width,y+.1),(x,y),(x+width*.7,y+.11)],tone,rng.uniform(.14,.37))
    return im
