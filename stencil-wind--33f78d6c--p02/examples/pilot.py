import numpy as np
n=40
c=.5
x=(np.arange(n)+.5)/n
s=.35
wave=lambda t: .5+.45*np.sinc(1/n)*np.cos(2*np.pi*(x-t))
for high in [False,True]:
    q=wave(0)
    for _ in range(28):
        prev=np.roll(q,1)
        d=q-prev
        e=np.roll(d,-1)
        slope=np.where(d*e>0,np.sign(d)*np.minimum(abs(d),abs(e)),0)
        face=q+(0.5*(1-c)*slope if high else 0)
        q=q-c*(face-np.roll(face,1))
    print('minmod' if high else 'upwind',np.mean(abs(q-wave(s))),np.mean(q)-.5)
