"""Generate original single-colour suit engravings and a contour-print playing mat."""
from pathlib import Path
import math
here=Path(__file__).parent
def save(name,body,view='0 0 160 116'):
    (here/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">{body}</svg>')
def line(d,w=1):
    return f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
def dot(x,y,r): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="currentColor"/>'
ray=line('M75 46 Q72 33 79 30 Q86 27 89 37 Q107 27 147 12 Q139 41 118 58 Q106 69 89 70 Q106 82 119 89 Q137 103 150 96 Q138 109 117 96 Q90 85 74 73 Q51 79 39 66 Q24 48 9 52 Q36 39 54 42 Q64 42 75 46Z',2.5)
for i in range(14):
    ray+=line(f'M{88+i*2:.1f} {43+i*.3:.1f} Q{112+i*.9:.1f} {32+i*.5:.1f} {141-i*1.7:.1f} {18+i*2.7:.1f}',.9)
for i in range(13):
    ray+=line(f'M{24+i*2.6:.1f} {49+i*.18:.1f} Q{49+i*1.1:.1f} {48+i*1.1:.1f} {68+i*.65:.1f} {65+i*.36:.1f}',.88)
ray+=line('M72 49Q77 42 82 41 M80 46Q91 49 81 64Q76 69 70 64 M86 50Q105 43 113 39 M88 54Q111 49 124 38 M89 60Q108 59 119 49',1.5)
ray+=dot(78,37,2)+dot(86,37,1.4)
for i in range(42):
    x=53+(i*19)%54;y=48+(i*7)%13
    ray+=dot(x,y,.45+(i%4)*.15)
shell=line('M74 91 Q59 92 49 95 L51 82 Q34 73 26 61 Q20 56 26 52 Q20 42 29 41 Q27 30 36 30 Q37 20 46 23 Q49 13 58 18 Q66 9 72 16 Q80 7 87 16 Q96 11 101 20 Q111 16 117 27 Q126 26 128 37 Q138 39 134 48 Q143 53 134 62 Q129 74 110 82 L111 95 Q98 90 87 92 Q81 104 74 91Z',2.5)
points=[(26,52),(29,41),(36,30),(46,23),(58,18),(72,16),(87,16),(101,20),(117,27),(128,37),(134,48),(134,62)]
for j,(x,y) in enumerate(points):
    for k in range(3):
        endx=x+k*1.7
        shell+=line(f'M{77+j*.7} 88 Q{(80+endx)/2+(j-6)*.9} {(87+y)/2-9} {endx} {y+2+k*1.4}',1 if k!=1 else .5)
for j in range(8):
    shell+=line(f'M{52+j*3} {77+j*1.2}Q{58+j*2} {82+j} {64+j*2} {86+j*.6}',.8)
shell+=line('M52 84L68 89L53 92Z M95 89L108 84L108 92Z M72 91Q82 98 90 90',1.4)
anchor=line('M77 32 L72 81 Q57 84 39 65 L47 63 L22 50 L24 79 L30 71 Q42 95 69 98 L80 107 L91 98 Q117 95 131 71 L137 78 L138 50 L113 63 L122 66 Q107 83 87 81 L83 32Z',2.5)
anchor+='<circle cx="80" cy="22" r="11" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="80" cy="22" r="6" fill="none" stroke="currentColor" stroke-width="1.4"/>'
anchor+=line('M49 39 Q79 45 112 35 L113 42 Q80 53 49 46Z M81 50L79 90 M31 62Q48 90 72 93 M91 93Q116 86 129 63',1.5)
for i in range(14):
    anchor+=line(f'M{76-i*.12} {50+i*2.4}l{4+i*.12} -3',.85)
for i in range(11):
    anchor+=line(f'M{36+i*3} {73+i*1.6}l-2 4 M{121-i*2.8} {76+i*1.4}l2 3',.85)
anchor+=line('M82 12C105 6 102 38 87 48C66 60 64 69 76 72C88 76 97 69 90 64 M83 14C101 8 98 36 85 45C59 62 62 72 76 76C90 79 102 68 91 62',1.4)
for n,art,color in [('ray',ray,'#335248'),('shell',shell,'#a33d2e'),('anchor',anchor,'#38485e')]:
    save(n,f'<g color="{color}">{art}</g>')
mat='<rect width="900" height="320" fill="#27574e"/><g fill="none" stroke="#aac0a9" stroke-width=".9" opacity=".35">'
for i in range(22):
    y=135+i*5
    mat+=f'<path d="M-35 {y+i*2} C30 {y-52} 87 {y-28} 114 {y+30} S190 {y+100} 243 {y+91} S364 {y+60} 445 {y+105}"/>'
    mat+=f'<path d="M{510+i*4} -30 C{640+i*3} 24 {715+i*3} 3 {745+i*3} 63 S{806+i*3} 104 930 {125+i*4}"/>'
mat+='</g>'
for x,y in [(155,53),(212,96),(559,233),(814,186),(665,80),(76,156),(476,59)]:
    mat+=f'<path d="M{x-4} {y}h8m-4 -4v8" stroke="#91afa4" opacity=".45"/>'
mat+=f'<g transform="translate(679 162) rotate(-14) scale(1.2)" color="#9ab4a1" opacity=".31">{ray}</g>'
save('mat',mat,'0 0 900 320')
