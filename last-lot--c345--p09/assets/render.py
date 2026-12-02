"""Render original ceramic catalogue plates. No imported models or textures."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT=Path(__file__).parent
# Normalized height, radius from foot to lip. Mouth stays visibly open.
profiles=[
 [(0,.24),(.05,.27),(.13,.30),(.28,.55),(.48,.67),(.61,.64),(.72,.53),(.81,.32),(.89,.25),(.96,.24),(.98,.28),(1,.28)],
 [(0,.30),(.06,.34),(.20,.56),(.42,.72),(.63,.75),(.76,.66),(.86,.44),(.93,.32),(1,.35)],
 [(0,.21),(.09,.29),(.15,.31),(.23,.48),(.37,.61),(.58,.75),(.82,.83),(1,.89)],
 [(0,.20),(.05,.26),(.22,.42),(.41,.55),(.53,.55),(.68,.42),(.78,.21),(.95,.17),(1,.20)],
 [(0,.28),(.07,.31),(.20,.59),(.43,.78),(.65,.75),(.80,.61),(.92,.33),(.97,.26),(1,.28)],
 [(0,.23),(.11,.30),(.18,.33),(.28,.49),(.66,.80),(.92,.93),(1,.95)],
 [(0,.24),(.07,.27),(.18,.34),(.47,.37),(.64,.38),(.75,.29),(.81,.20),(.96,.19),(1,.23)],
 [(0,.29),(.07,.32),(.19,.55),(.37,.70),(.64,.72),(.80,.65),(.91,.40),(.97,.36),(1,.39)],
 [(0,.22),(.10,.25),(.16,.36),(.29,.53),(.52,.70),(.80,.82),(.97,.86),(1,.86)]]
def render(i):
    rng=np.random.default_rng(930+i);w,h=810,600
    y,x=np.mgrid[:h,:w];cx,base=405,532
    height=[405,330,196,425,337,205,400,312,190][i]
    rad=[230,230,237,234,232,229,239,243,254][i]
    t=np.clip((base-y)/height,0,1)
    pr=np.array(profiles[i]);tt=np.linspace(0,1,1201)
    rr=np.interp(tt,pr[:,0],pr[:,1])
    win=np.hanning(31);rr=np.convolve(np.pad(rr,15,mode='edge'),win/win.sum(),mode='valid')
    r=np.interp(t,tt,rr)*rad
    u=(x-cx)/r;co=np.sqrt(np.clip(1-u**2,0,1));angle=np.arcsin(np.clip(u,-1,1))
    slope=np.interp(t,tt,np.gradient(rr,tt))*rad/height
    norm=np.sqrt(1+slope*slope)
    diffuse=np.maximum(0, (-.55*u+.68*co-.48*slope)/norm)
    radial=np.sqrt(((x-365)/750)**2+((y-270)/720)**2)
    bg=np.maximum(0,1-radial)[:,:,None]*np.array([23,33,32])+[26,49,49]
    bg+=rng.normal(0,1.45,(h,w,1))
    shadow=0.48*np.exp(-(((x-cx-27)/157)**2+((y-base-4)/13)**2))*np.array((y>=base-12))
    bg*=1-shadow[:,:,None]
    tones=([220,211,178],[175,79,51],[139,171,143]); ink=([37,66,90],[232,194,141],[63,101,90])
    body=np.zeros((h,w,3))+tones[i//3]
    arc=t+.026*(1-co);rib=(np.sin(arc*105+np.sin(angle*3)*.2)+1)/2
    if i//3==0:
        # Freehand-inspired repeating ocean chevrons, reserved neck rings.
        wave=np.cos(angle*11+arc*5)
        motif=(np.cos(arc*110-6.4*wave+.7*np.sin(arc*32))>.02)&(arc>.19)&(arc<.68)
        rings=((abs(arc-.735)<.015)|(abs(arc-.77)<.005)|(abs(arc-.145)<.009)|(abs(arc-.955)<.012))
    elif i//3==1:
        motif=(np.sin(angle*19+np.sin(arc*12)*2.2)>0.67)&(arc>.18)&(arc<.72)
        rings=(abs(arc-.79)<.006)|(abs(arc-.82)<.011)|(abs(arc-.14)<.013)
    else:
        motif=(np.cos(angle*22+arc*2)>0.80)&(arc>.12)&(arc<.84)
        rings=(abs(arc-.87)<.012)|(abs(arc-.10)<.014)
    mix=np.where(rings,.97,np.where(motif,.85 if i//3==0 else .42,0))
    body=body*(1-mix[:,:,None])+np.array(ink[i//3])*mix[:,:,None]
    glaze=.57+.56*diffuse+.035*rib+.032*np.sin(arc*270+angle*1.25)
    speck=rng.normal(0,2.4,(h,w))+np.where(rng.random((h,w))>.992,-15,0)
    sheen=16*np.exp(-((u+.39)/.13)**2)*np.exp(-((t-.54)/.42)**4)
    color=body*glaze[:,:,None]+(speck+sheen)[:,:,None]
    bottom=base+5*co;top=base-height+5*co
    mask=(np.abs(u)<1)&(y<=bottom)&(y>=top)
    bg[mask]=color[mask]
    im=Image.fromarray(np.uint8(np.clip(bg,0,255)))
    d=ImageDraw.Draw(im);top=int(base-height+2);mouth=int(pr[-1,1]*rad);ry=max(4,int(mouth*.13))
    lip=tuple(tones[i//3]);d.ellipse((cx-mouth,top-ry,cx+mouth,top+ry),fill=lip)
    d.ellipse((cx-mouth+3,top-ry+2,cx+mouth-3,top+ry-2),fill=tuple(int(j*.35) for j in lip))
    d.arc((cx-mouth,top-ry,cx+mouth,top+ry),0,180,fill=tuple(min(255,int(j*1.16)) for j in lip),width=2)
    im.save(OUT/f'lot-{i}.webp',quality=88,method=5)
if __name__=='__main__':
    for i in range(9):render(i)
