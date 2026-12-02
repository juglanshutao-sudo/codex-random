"""Draw the original copperplate-style postage vignette from a sampled Möbius strip."""
from math import cos, sin, pi
from pathlib import Path
def sample(t, v):
    r=1+v*cos(t/2)
    x,y,z=r*cos(t),r*sin(t),v*sin(t/2)
    # Project into view and sort far-to-near using the orthogonal depth coordinate.
    return (95+63*(x*.96-y*.28),49+46*(x*.28*.48+y*.96*.48-z*.88),
            x*.28*.88+y*.96*.88+z*.48)
def poly(points):
    return ' '.join('%.2f,%.2f'%p[:2] for p in points)
patches=[]
N=88
for i in range(N):
    t=-pi/2+2*pi*i/N
    nt=t+2*pi/N
    corners=[sample(t,-.4),sample(nt,-.4),sample(nt,.4),sample(t,.4)]
    patches.append((sum(p[2] for p in corners),i,t,nt,corners))
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190 96" fill="none" aria-hidden="true">']
for _,i,t,nt,corners in sorted(patches):
    s.append('<polygon points="%s" fill="#aed0bf" stroke="#aed0bf" stroke-width="1"/>'%poly(corners))
    for j in range(12):
        v=-.4+.8*j/11
        s.append('<polyline points="%s" stroke="#173b43" stroke-width="%s"/>'%(poly([sample(t,v),sample(nt,v)]),'.95' if j in (0,11) else '.46'))
    if i%3==0:
        s.append('<polyline points="%s" stroke="#173b43" stroke-width=".42"/>'%poly([corners[0],corners[3]]))
s.append('</svg>')
Path(__file__).with_name('ribbon.svg').write_text('\n'.join(s))
