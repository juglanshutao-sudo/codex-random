"""Carbon Chorus. Original deterministic gesture score and deposit simulation."""
from dataclasses import dataclass
from math import cos, sin, pi, tau, exp, hypot
import random

import numpy as np
from PIL import Image, ImageDraw

DURATION = 22
RATE = 96
STILLS = [(3, "call"), (9, "assembly"), (15.5, "compression"), (18.375, "erasure"), (21.75, "reply")]
MOVEMENTS = [(0, 4, "Call"), (4, 10, "Assembly"), (10, 16, "Compression"), (16, 22, "Transfer")]


def smooth(v):
    v = min(1., max(0., v))
    return v*v*(3.-2.*v)


# Normalized instants, shaft resonance and weight for the short–long signature.
ACCENTS = ((.17, 440., .77), (.40, 550., 1.), (.79, 330., .84))
CALL_START, CALL_LENGTH = .18, 2.40
REPLY_START, REPLY_LENGTH = 19.55, 1.25


def signature_progress(t, start, duration):
    return (t-start)/duration


def touch_strength(progress):
    return sum(weight*exp(-.5*((progress-at)/.037)**2) for at,_,weight in ACCENTS)


def call(u):
    return .245*u, -.143*sin(pi*1.55*u)*sin(pi*u) - .035*u


@dataclass
class Pencil:
    offset: float
    delay: float
    phase: float
    pressure: float
    weight: float
    entrance: float
    lift: float


class Score:
    def __init__(self, seed):
        r = random.Random(seed)
        self.angle = r.uniform(-.24,.24)
        self.bend = r.uniform(.83,1.22)
        self.drift = r.uniform(-.045,.045)
        self.pencils = [Pencil(0, 0, r.uniform(0,tau), .95, 1.68, CALL_START, 15.95)]
        for j in range(40):
            # Small clusters alternate with breathing room in the fan.
            z = (j-19.5)/20
            z += .064*sin(9*z) + r.uniform(-.016,.016)
            self.pencils.append(Pencil(z, r.uniform(.15,.64)+.68*abs(z), r.uniform(0,tau),
                r.uniform(.40,.94), r.uniform(.48,1.08), 3.00+abs(z)*1.4+r.uniform(0,.46),
                r.uniform(14.65,15.82)))
        self.pencils.append(Pencil(0,0,.8,.97,2.65,REPLY_START,REPLY_START+REPLY_LENGTH))

    def point(self, t, i):
        p = self.pencils[i]
        if not p.entrance <= t <= p.lift:
            return None
        if i == len(self.pencils)-1:
            u = smooth(signature_progress(t, REPLY_START, REPLY_LENGTH))
            x,y = call(u)
            return .105+x*1.02, .775+y*1.02
        q = max(0.,t-p.delay)
        if q < 4:
            if i == 0 and CALL_START+CALL_LENGTH < q < 3.96:
                return None
            u = smooth(signature_progress(q, CALL_START, CALL_LENGTH)) if i == 0 else smooth(q/4)
            x,y = call(u)
            x += .075
            y += .59 + p.offset*.045*sin(u*pi*.8)
        elif q < 10:
            u = (q-4)/6
            # Two vanishing points and an asymmetric lift split the chorus into folded leaves.
            a = sin(pi*u)
            x = .32+.52*u + p.offset*.035*a*sin(tau*u)
            y = .555-.055*u - self.bend*.17*sin(tau*u)*a + self.drift*a
            y += p.offset*(.026*(1-u)+.265*a)*cos(1.26*pi*u+.23)
            y += .019*sin(p.phase+tau*u)*a
        else:
            u = (q-10)/5.8
            a = tau*(2.9*u + .38*u*u)
            rx = (.16-.075*u)*(1+.23*p.offset)
            ry = (.23-.058*u)*(1-.19*p.offset)
            # A sheared orbit tightens and precesses into an eye rather than a flat disc.
            x = .68 + rx*cos(a) + .042*sin(a) + .052*u
            y = .50 + ry*sin(a) + .043*sin(2*a+self.angle)*sin(a*.5)**2
            join = smooth((q-10)/.78)
            x += (.16-rx)*(1-join)
            x += .014*p.offset*sin(a*1.45)*join
            y += .040*p.offset*sin(a*.75)*join
            if i==0 and q>15.05:
                departure=smooth((q-15.05)/.90)
                x=x*(1-departure)+.955*departure
                y=y*(1-departure)+.25*departure
        flutter = .0014*(.5+abs(p.offset))
        x += flutter*sin(q*11.1+p.phase)
        y += flutter*sin(q*16.7+p.phase*1.7)
        return x,y


def paper(width,height,rng):
    def field(cols,rows):
        bits=rng.integers(55,200,(rows,cols),dtype=np.uint8)
        return np.asarray(Image.fromarray(bits).resize((width,height),Image.Resampling.BICUBIC),dtype=np.float32)-128
    grain=rng.normal(0,1,(height,width)).astype(np.float32)
    fibre=field(max(10,width//10),max(10,height//2))
    broad=field(15,8)
    y,x=np.ogrid[:height,:width]
    shade=1.8*((x-width*.43)/width)**2 + 3.0*((y-height*.45)/height)**2
    tone=(grain*2.0+fibre*.060+broad*.051-shade).astype(np.float32)
    return np.array([237,229,207],np.float32)+tone[:,:,None], np.clip(.89+grain*.11+fibre*.0019,.54,1.20)


class Sheet:
    def __init__(self, seed, width):
        self.width=width
        self.height=width*9//16
        self.score=Score(seed)
        self.rng=random.Random(seed ^ 0x2C48)
        nr=np.random.default_rng(seed)
        self.paper,self.tooth=paper(width,self.height,nr)
        self.ink=np.zeros((self.height,width),np.float32)
        self.red=np.zeros_like(self.ink)
        self.erased=np.zeros_like(self.ink,dtype=bool)
        self.xcoord=np.arange(width)[None,:]/width
        self.ycoord=np.arange(self.height)[:,None]/self.height
        self.rag=.019*np.sin(24*self.ycoord)+.009*np.sin(65*self.ycoord+.4)+.005*np.sin(121*self.ycoord)
        self.previous={}
        self.last_tick=-1

    def advance(self,tick):
        """Integrate each 1/96-second tick exactly once in ascending time."""
        # Collect deposits in the same 1/24-second intervals at every playback rate.
        while self.last_tick<tick:
            stop=min(tick, (self.last_tick//4+1)*4 if self.last_tick>=0 else 0)
            if stop<=self.last_tick:
                stop=self.last_tick+4
            self._deposit(self.last_tick+1,stop)
            self.last_tick=stop

    def _deposit(self,start,stop):
        w,h=self.width,self.height
        masks=[Image.new("L",(w,h)) for _ in range(2)]
        draws=[ImageDraw.Draw(m) for m in masks]
        bounds=[[],[]]
        for tick in range(start,stop+1):
            t=tick/RATE
            for i,p in enumerate(self.score.pencils):
                point=self.score.point(t,i)
                if point is None:
                    continue
                x,y=point[0]*w,point[1]*h
                prev=self.previous.get(i,(x,y))
                self.previous[i]=(x,y)
                channel=int(i==0)
                bounds[channel].extend((prev,(x,y)))
                draw=draws[channel]
                dx,dy=x-prev[0],y-prev[1]
                length=max(.1,hypot(dx,dy))
                nx,ny=-dy/length,dx/length
                pulse=.67+.29*sin(t*4.2+p.phase)+.08*cos(t*13-p.phase)
                if i==0 or i==len(self.score.pencils)-1:
                    pulse*=smooth((t-p.entrance)/.12)*(.22+.78*smooth((p.lift-t)/.18))
                if i == 0 and t <= CALL_START+CALL_LENGTH:
                    beat = signature_progress(t,CALL_START,CALL_LENGTH)
                    pulse *= .48+1.77*touch_strength(beat)
                elif i == len(self.score.pencils)-1:
                    beat = signature_progress(t,REPLY_START,REPLY_LENGTH)
                    pulse *= .53+1.72*touch_strength(beat)
                pressure=p.pressure*pulse
                width=max(1,round((.65+2.1*pressure)*p.weight*w/768))
                dark=int(30+114*pressure)
                draw.line((prev,(x,y)),fill=dark,width=width)
                if self.rng.random()<.68:
                    # Broken side-of-pencil streak and one loose grain beside the nib.
                    d=self.rng.uniform(-3.4,3.4)*(w/768)*(1.2+pressure)
                    draw.line((prev[0]+nx*d,prev[1]+ny*d,x+nx*d,y+ny*d),fill=int(12+43*pressure),width=1)
                    d=self.rng.uniform(-6.4,6.4)*w/768
                    draw.point((x+nx*d,y+ny*d),fill=int(22+36*pressure))
        for mask,pts,layer in zip(masks,bounds,(self.ink,self.red)):
            if not pts: continue
            left=max(0,int(min(pt[0] for pt in pts))-16)
            right=min(w,int(max(pt[0] for pt in pts))+17)
            top=max(0,int(min(pt[1] for pt in pts))-16)
            bottom=min(h,int(max(pt[1] for pt in pts))+17)
            box=(left,top,right,bottom)
            sl=np.s_[top:bottom,left:right]
            load=np.asarray(mask.crop(box),dtype=np.float32)/255
            layer[sl]+=(1-layer[sl])*load*self.tooth[sl]
        t=stop/RATE
        if 16.05<=t<=19.81:
            u=smooth((t-16.05)/3.72)
            front=-.07+1.16*u
            cleared=(self.xcoord < front+self.rag) & ~self.erased
            # Surviving oil binds graphite in the tooth of the paper.
            self.ink[cleared]*=.13+.14*self.tooth[cleared]
            self.red[cleared]*=.10+.11*self.tooth[cleared]
            self.erased |= cleared

    def image(self):
        graphite=np.clip(self.ink*(.67+.33*self.tooth),0,.98)
        oxide=np.clip(self.red*(.67+.33*self.tooth),0,.98)
        image=self.paper+(np.array([29,35,36],np.float32)-self.paper)*graphite[:,:,None]
        image+=(np.array([150,54,32],np.float32)-image)*oxide[:,:,None]
        return Image.fromarray(np.clip(image,0,255).astype(np.uint8))
