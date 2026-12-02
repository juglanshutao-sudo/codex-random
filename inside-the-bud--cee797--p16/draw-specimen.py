"""Original vector engraving. The axis and leaflet veins are parameterized by hand."""
from math import sin,cos,pi
from pathlib import Path
ink='#425b46'
out=['<svg xmlns="http://www.w3.org/2000/svg" width="404" height="172" viewBox="0 0 404 172"><g stroke="'+ink+'" stroke-linecap="round" stroke-linejoin="round" fill="none">']
def path(d,w=1,fill='none'):
    out.append(f'<path d="{d}" stroke-width="{w}" fill="{fill}"/>')
def line(x,y,u,v,w=.55):
    path(f'M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}',w)
def leaf(x,y,l,w,a):
    ca,sa=cos(a),sin(a)
    def p(t,q):
        return x+t*l*ca-q*sa,y+t*l*sa+q*ca
    pts=[p(i/25,sin(pi*i/25)**.85*w*(1+.07*cos(i*2.1))) for i in range(26)]+[p(i/25,-sin(pi*i/25)**.95*w*(.83+.08*sin(i*2.2))) for i in range(24,-1,-1)]
    path('M'+'L'.join(f'{u:.1f} {v:.1f}' for u,v in pts)+'Z',.9,'#e9ebdc')
    line(*p(0,0),*p(1,0),.8)
    for s in (-1,1):
        for k in range(1,25):
            t=k/28;end=min(.99,t+.13)
            u,v=p(t,0);U,V=p(end,s*sin(pi*end)**.93*w*.85)
            a1,b=p(t+.06,s*sin(pi*end)*w*.15)
            path(f'M{u:.1f},{v:.1f} Q{a1:.1f},{b:.1f} {U:.1f},{V:.1f}',.36)
def pod(x,y,a,l,w):
    out.append(f'<g transform="translate({x} {y}) rotate({a})">')
    path(f'M0 0 Q{l*.43} {-w*1.8} {l} 0 Q{l*.57} {w*1.9} 0 0Z',1.3,'#ecebd8')
    for k in range(1,20):
        f=k/20;t=l*f;h=w*4*f*(1-f)
        path(f'M{t:.1f} {-h*.78:.1f}q{w*.2} {h*.6:.1f} {w*.06} {h*1.45:.1f}',.4)
    path(f'M1 1Q{l*.45} {w*1.25} {l} 0',.85);out.append('</g>')
path('M7 149C79 145 125 117 174 91S285 53 371 18',2.1)
path('M7 151C91 144 129 117 180 92S270 65 365 22',.7)
for x,y,l,w,a in [(94,130,64,14,-2.16),(143,108,59,12,-1.83),(146,107,62,13,.61),(198,81,60,12,-1.97),(245,64,57,11,-1.61),(287,51,50,10,-1.52),(334,32,34,8,-1.49),(347,28,44,8,.22),(101,131,53,11,.35)]:leaf(x,y,l,w,a)
path('M174 92Q188 101 187 112M218 73Q237 82 239 94M284 52Q300 57 302 73',1.4)
pod(187,111,24,65,11);pod(239,93,18,70,12);pod(302,72,-7,55,9)
path('M355 25Q380 19 385 10T378 4Q369 6 374 13Q378 17 381 12',1)
out.append('</g></svg>')
Path('specimen.svg').write_text(''.join(out))
