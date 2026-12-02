"""Render an original scalable sky and two hatched ridges from fixed analytic profiles."""
from pathlib import Path
from math import sin,cos
from random import Random
r=Random(3612)
elements=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 510" preserveAspectRatio="xMidYMid slice">','<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#102d3a"/><stop offset="1" stop-color="#213e48"/></linearGradient></defs><path fill="url(#sky)" d="M0 0h800v510H0z"/>']
for i in range(200):
 x,y=r.randrange(800),r.randrange(470)
 elements.append(f'<circle cx="{x}" cy="{y}" r="{r.choice([.5,.7,1])}" fill="#e6dfc9" opacity="{r.uniform(.23,.75):.2f}"/>')
for x,y in [(83,85),(680,125),(732,272),(111,306),(585,36)]:
 elements.append(f'<path d="M{x-4} {y}h8m-4 -5v10" stroke="#c5b39b" stroke-width=".8"/>')
elements.append('<g fill="none" stroke="#b5b9a7" opacity=".18" stroke-width="1"><circle cx="406" cy="195" r="176" stroke-dasharray="2 6"/><circle cx="406" cy="195" r="234"/><path d="M0 308Q262 48 800 100M130 510Q147 260 680 0"/></g>')
def height(x,offset):
 return offset+23*sin(x*.008+.4)+18*cos(x*.019+.1)+9*sin(x*.033)+6*cos(x*.057)+2*sin(x*.107)
for offset,ink,hatch,phase in [(420,'#284750','#708687',0),(461,'#18333c','#527477',130),(494,'#132933','#476068',240)]:
 points=[(x,round(height(x+phase,offset))) for x in range(-10,817,3)]
 elements.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in points)+' 816,526 -10,526" fill="'+ink+'"/>')
 elements.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+'" fill="none" stroke="'+hatch+'" opacity=".8" stroke-width=".8"/>')
 for x,y in points:
  distance=r.randrange(8,43);dx=-distance*.55
  elements.append(f'<path d="M{x} {y+2}q{dx*.6:.1f} {distance*.7:.1f} {dx:.1f} {distance}" fill="none" stroke="{hatch}" opacity=".52" stroke-width=".6"/>')
elements.append('</svg>')
(Path(__file__).resolve().parents[1]/'sky.svg').write_text(''.join(elements))
