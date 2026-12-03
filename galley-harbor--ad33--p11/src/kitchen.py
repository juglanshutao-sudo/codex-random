"""Close-mic kitchen gestures, staged as contact plus a responding surface."""
import numpy as np
from foley import TAU, RATE, add, clock, fade, hit, noise, normalize, rng


def gesture(kind,seconds,key):
    t=clock(seconds)
    r=rng(key)
    out=np.zeros_like(t)
    if kind=="board":
        # The blade releases against the board, slides the pile aside, then starts again.
        for beat,depth in [(0,.70),(.32,.92),(.57,.52),(.85,1),(1.53,.65),(1.85,.93),(2.14,.57)]:
            at=.04+beat
            add(out,at,hit(r.uniform(210,265),.22,"wood",key+str(beat)),depth)
            q=clock(.105)
            blade=noise(q,r,1400,7900)*np.exp(-q/.011)
            add(out,at+.003,blade,.6*depth)
        q=clock(.52)
        add(out,2.57,noise(q,r,800,4800)*fade(q,.14,.10),.19)
    elif kind=="place":
        # Set a plate on wood, lay down a fork; two different resonant bodies answer.
        for at,hz,mat,s in [(.05,197,"wood",.67),(.06,860,"bowl",.35),(.78,1720,"iron",.68),
                             (.827,1012,"bowl",.42),(1.36,2040,"iron",.28),(1.402,1025,"bowl",.24)]:
            add(out,at,hit(hz,.79,mat,key+str(at)),s)
    elif kind=="rim":
        # Circular stirring meets the rim at varying pressure, then the hand lifts.
        for i,at in enumerate([.05,.49,1.0,1.54,2.06,2.61]):
            q=clock(.36)
            smear=noise(q,r,570,4700)*fade(q,.12,.17)
            add(out,at,smear,.15 if i!=5 else .08)
            add(out,at+.21,hit(900+i%3*135,.57,"bowl",key+str(i)),.29+i%2*.11)
    elif kind=="ignite":
        for i,at in enumerate([.05,.23,.41,.6,.79]):
            q=clock(.029)
            add(out,at,noise(q,r,1250,6900)*np.exp(-q/.0032),.88-i*.045)
        q=clock(1.01)
        add(out,.88,noise(q,r,130,2300)*fade(q,.026,.64),.49)
    elif kind=="simmer":
        hiss=noise(t,r,1300,7100)*(.12+.06*np.sin(3*t))*fade(t,.28,.64)
        out+=hiss
        for _ in range(round(seconds*15)):
            at=r.uniform(0,seconds)
            q=clock(r.uniform(.023,.103))
            hz=r.uniform(410,1290)*np.exp(-q/r.uniform(.06,.19))
            bubble=np.sin(TAU*np.cumsum(hz)/RATE)*fade(q,.004,.011)*np.exp(-q/.023)
            add(out,at,bubble,r.uniform(.27,.75))
    else:
        raise ValueError(kind)
    return normalize(out*fade(t,.002,.08),1)
