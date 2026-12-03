"""Original woodcut-style coastal comic. Deterministic geometry; no source art."""
from pathlib import Path
import random, math, subprocess
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parents[1]
r=random.Random(1948)
ink="#203737"; paper="#f6ecce"; teal="#89a99a"; rust="#c76640"
out=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="650" viewBox="0 0 960 650">']
def emit(s):out.append(s)
def path(d,f,stroke='none',w=1):emit(f'<path d="{d}" fill="{f}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
def rect(x,y,w,h,c):emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def circle(x,y,n,c):emit(f'<circle cx="{x}" cy="{y}" r="{n}" fill="{c}"/>')
def line(x1,y1,x2,y2,c,w):path(f'M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}','none',c,w)
def person(x,y,scale,flip,coat):
    emit(f'<g transform="translate({x} {y}) scale({scale*flip} {scale})">')
    path('M-9 19 Q-26 19 -35 31 L-58 94 L37 98 Q32 45 15 28 L10 19Z',coat,ink,3)
    path('M-12 -15 Q2 -27 14 -16 L17 -3 L23 4 L17 6 Q19 19 9 20 L7 27 L-4 24 L-11 13Z',paper,ink,2.8)
    path('M-18 -10 Q-17 -37 2 -35 Q14 -33 16 -20 L26 -16 L25 -12 L-4 -14 L-10 -3 L-11 12 L-16 9Z',ink)
    path('M-16 -18 Q0 -25 16 -19','none',teal,3)
    path('M-10 16 L10 24 L16 21 L19 29 L4 38 L-21 24Z',rust,ink,2)
    path('M-19 25 L-5 33 L-33 49 L-28 36 L-43 40Z',rust,ink,2)
    path('M-10 33 L-16 65 L-25 93 M11 35 Q12 60 23 80 M-23 42 L-33 65 M16 61 L23 67','none',ink,2.5)
    for n in range(10):line(-17-n*2,44+n*3,-22-n*2,58+n*3,ink,1.3)
    circle(12,-5,1.8,ink);line(12,9,16,8,ink,1.4)
    emit('</g>')
def tower(x,y,s):
    emit(f'<g transform="translate({x} {y}) scale({s})">')
    path('M-17 2 L-10 -101 L12 -101 L24 2Z',paper,ink,3.2)
    path('M-13 -60 L15 -78 L18 -47 L-15 -28Z',rust,ink,2)
    rect(-12,-120,26,18,teal);rect(-15,-104,32,6,ink)
    path('M-19 -119 L1 -135 L20 -119Z',ink)
    for x in [-10,-2,6,13]:line(x,-118,x,-105,ink,2)
    line(1,-136,1,-144,ink,2);rect(-1,-17,8,18,ink)
    emit('</g>')
panels=[(12,12,936,263),(12,287,461,351),(486,287,462,351)]
rect(0,0,960,650,paper)
for i,(x,y,w,h) in enumerate(panels):
    emit(f'<defs><clipPath id="p{i}"><rect width="{w}" height="{h}"/></clipPath></defs><g transform="translate({x} {y})" clip-path="url(#p{i})">')
    rect(0,0,w,h,['#ccd1b9','#aec1b2','#eac997'][i])
    sun=(w*[.60,.22,.68][i],h*[.32,.38,.34][i])
    circle(*sun,[42,37,48][i],['#e3a469','#e4d6ad','#dd8b55'][i])
    for k in range(52):
        sx=r.randrange(w);sy=r.randrange(int(h*.63));line(sx,sy,sx+r.randrange(2,26),sy, '#a5b49e',.8)
    horizon=round(h*[.60,.64,.65][i])
    path(f'M0 {horizon+8} Q{w*.2} {horizon-39} {w*.35} {horizon-12} T{w*.68} {horizon-22} T{w} {horizon-19} V{h} H0Z','#74938a')
    rect(0,horizon,w,h-horizon,'#577f79')
    for k in range(w//3):
        sx=r.randrange(w);sy=r.randrange(horizon,h);d=r.randrange(4,44)
        path(f'M{sx} {sy} q{d*.4:.1f} -2 {d} 0', 'none',r.choice([paper,teal,ink]),r.uniform(.7,1.7))
    tx=w*[.53,.66,.25][i];ty=horizon+10
    path(f'M{tx-115} {ty+15} l78 -18 24 -7 17 5 23 -4 42 9 60 16Z',ink)
    tower(tx,ty-7,[.79,.92,.50][i])
    for bx,by in [(w*.42,h*.23),(w*.457,h*.27),(w*.65,h*.19)]:
        path(f'M{bx} {by} q5 -2 9 3 q3 -6 9 -7','none',ink,1.7)
    path(f'M0 {h*.83} l{w*.09} -17 {w*.13} 16 {w*.11} -8 {w*.1} 20 {w*.16} -8 {w*.11} -6 {w*.17} -17 {w*.13} 4 V{h} H0Z',ink)
    for k in range(w//5):
        sx=r.randrange(w);sy=r.uniform(h*.89,h)
        line(sx,sy,sx+r.randrange(2,11),sy-r.randrange(2,7),teal,1.2)
    if i==0: person(228,195,.94,1,teal);person(739,187,1.10,-1,paper)
    elif i==1: person(83,240,1.65,1,teal);person(367,231,1.62,-1,paper)
    else: person(105,247,1.44,1,teal);person(370,259,1.25,-1,paper)
    emit('</g>');emit(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{ink}" stroke-width="4"/>')
emit('</svg>')
with TemporaryDirectory() as d:
    svg=Path(d)/'page.svg';svg.write_text(''.join(out))
    subprocess.run(['inkscape',str(svg),'-o',str(root/'assets/coast.png')],check=True)
