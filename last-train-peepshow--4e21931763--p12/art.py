"""Original six printing plates. The same compound paths drive cut edges and projection."""
from html import escape
from optics import *
import random
INK=['#173234','#783e32','#b76545','#313e47','#89554c','#efb385']
GOLD='#f6ce85'
def path(d,fill,extra=''):
    return f'<path d="{d}" fill="{fill}" {extra}/>'
def rect(x,y,w,h,fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'
def dot(x,y,r,fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'
def line(x1,y1,x2,y2,c,sw=.3,dash=''):
    return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash or "none"}"/>'
def txt(x,y,s,t,c='#183333',anchor='start',font='Noto Sans CJK SC, sans-serif',extra=''):
    return f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{anchor}" font-family="{font}" font-size="{s}" {extra}>{escape(t)}</text>'
def polygon(pts):
    return 'M'+' L'.join(f'{x:.2f} {y:.2f}' for x,y in pts)+' Z'
def outline(i):
    return polygon([(0,0),(180,0),(180,88),(0,88)])+' '+ ' '.join(polygon(silhouette(x,i)) for x in CENTRES if i<5)
def scenery(i):
    parts=[]
    add=parts.append
    if i==0:
        add(rect(0,0,180,2,'#df935c'))
        add(rect(0,84,180,4,'#df935c'))
        add(txt(7,10,2.45,'夜 行 本  ·  卷 一',GOLD))
        add(txt(173,10,2.55,'23:57   /   LAST SERVICE',GOLD,'end','monospace'))
        add(txt(90,17.4,6.3,'末班车从书里开过','#fff0c9','middle','Noto Serif CJK SC, serif'))
        for x,mark,title in zip(CENTRES,MARKS,TITLES):
            # Wide glass seal, interrupted strips, rivets and brass highlights.
            add(f'<rect x="{x-19.5}" y="22.5" width="39" height="40" rx="4" fill="#213d3c" stroke="#9eab89" stroke-width=".45"/>')
            add(f'<rect x="{x-18.5}" y="23.5" width="37" height="38" rx="3.5" fill="none" stroke="#be8b61" stroke-width=".55"/>')
            for sign in (-1,1):
                for yy in (21.3,64.1):
                    add(dot(x+sign*19.8,yy,.52,'#b69972'))
            add(txt(x,69,3.5,mark+'  '+title,'#fbe9c2','middle'))
        for x in (0,58,114,170):
            for y in (38,40,42,44,46):
                add(line(x,y,x+10,y-.6,'#789084',.32))
        add(line(5,72,175,72,'#859587'))
        for x,lines in zip(CENTRES,[('尾灯拐了弯。','手套落了，手还举着。'),('车轮轻轻一跳。','她把手套贴上了玻璃。'),('长椅下落着一只手套。','他翻开明早的失物簿。')]):
            add(txt(x,77,2.75,lines[0],'#ecd7af','middle','Noto Serif CJK SC, serif'))
            add(txt(x,81,2.75,lines[1],'#ecd7af','middle','Noto Serif CJK SC, serif'))
    elif i==1:
        for x in range(-30,200,8):
            add(path(f'M{x} 2 l15 22 h-1.6 l-15 -22z','#c8794e'))
            add(line(x,2,x+15,24,'#e5ab78',.23))
        for y in (9,11,14,17):add(line(0,y,180,y+5,'#e4a16a',.4))
        for x in CENTRES:
            add(path(f'M{x-30} 67 l60 -9 v3 l-60 10z','#d68a5d'))
            for k in range(9):
                add(line(x-26+k*6,72,x-30+k*6,77,'#e1a46c',.6))
    elif i==2:
        for x in CENTRES:
            for rad in (26,28,29):
                add(f'<ellipse cx="{x+2}" cy="27" rx="{rad}" ry="18" fill="none" stroke="#763b34" stroke-width=".65"/>')
            for jj in (-26,26):
                for k in (-1,.5,2):
                    add(line(x+jj+k,11,x+jj+k,70,'#854436',.6))
            for y in (63,65,67): add(line(x-26,y,x+25,y+1,'#e9a66d',.5))
    elif i==3:
        for j,x in enumerate(CENTRES):
            # Printed creases on the actual cut figures; scarlet is the story's recurring colour.
            if j<2: add(path(f'M{x-13} 47 l4 -2 4 4 -3 .8 -3 -2 -2 8z','#a9b3a4'))
            if j==0:
                add(dot(x-14,27.1,3.6,'#dfbe83'))
                add(dot(x-14,27.1,3.15,'#394b4b'))
                add(line(x-14,27.1,x-15.0,24.9,'#f4d9a4',.45))
                add(line(x-14,27.1,x-15.9,26.1,'#f4d9a4',.45))
                add(path(f'M{x-21} 38 l6 -1 1 6 -4 1z','#ef6748'))
            elif j==1:
                add(line(x-24,19,x+24,19,'#d4a97b',.65))
                add(path(f'M{x+4.4} 26 l1.6 2.3 h-3.2z','#cab79a'))
                add(path(f'M{x-6} 46 l3 -4 3 1 -.6 3 -4 2z','#ef6748'))
            else:
                add(path(f'M{x-16} 36 l8 -1.0 4 2 -11 1.7z','#caa26d'))
                add(dot(x-10.2,36.6,.7,'#f5d695'))
                add(path(f'M{x-15} 47 l3 -1.7 3 4 -2.1 2.3z','#cead79'))
                add(path(f'M{x-21.7} 53.5 l5.2 -1.7 2.0 6.8 -5.4 1.6z','#d6bd90'))
                add(line(x-20.5,55.4,x-16.5,54.2,'#564b42',.4))
                add(line(x-20.2,57,x-17.2,56.1,'#564b42',.35))
                for yy in (52,55,58): add(dot(x-9,yy,.48,'#e6c285'))
                add(path(f'M{x-4} 51 l3 -3 0 5 -2 1z','#ef6748'))
            add(line(x-10,52,x-11,62,'#91a49e',.48))
            add(line(x-9,61,x-8,67,'#91a49e',.45))
            add(path(f'M{x-10} 39 l3 .6 -.6 1.6 -2.7 -1z','#dda989'))
            for y in (70,71.5,75): add(line(x-29,y,x+30,y-2,'#a8afa1',.35))
    elif i==4:
        for x in range(2,180,4):
            for y in (66.4,70.5,75,79):
                if (int(x)+int(y))%3: add(rect(x,y,1.25,1.75,'#e5b27d'))
        for x in CENTRES:
            if x==CENTRES[2]:
                add(dot(x+21,34.5,2.35,'#ffd69b'));add(dot(x+21,34.5,1.5,'#ed8155'))
                add(line(x+21,39,x+21,60,'#ddaa79',.5))
            add(rect(x+20,60.4,1,1.45,'#f8c884'))
            add(line(x-28,66,x+28,64.3,'#e9ac76',.3))
    else:
        # Sky in strata with hand-plotted sun trails and original railway architecture.
        for y,h,c in [(0,12,'#524659'),(12,8,'#866071'),(20,8,'#ad7477'),(28,8,'#c9877a'),(36,9,'#dfa27c'),(45,43,'#e9b783')]:
            add(rect(0,y,180,h,c))
        rng=random.Random(571)
        for _ in range(105):
            x=rng.uniform(0,180); y=rng.uniform(4,34)
            add(line(round(x,2),round(y,2),round(x+rng.uniform(.3,4),2),round(y,2),'#ecd2ad',.19))
        for j,x in enumerate(CENTRES):
            sx=x+8-j*1.3; sy=30+j*1.2
            add(dot(sx,sy,8,'#ffe1a2'))
            for y in (sy+2.6,sy+4.1,sy+6.3):
                add(line(sx-8,y,sx+8,y,'#d99079',.45))
            for k in range(9):
                xx=x-28+k*7; yy=41+((k*7+j*5)%9)
                add(rect(xx,yy,6,57-yy,'#be8873'))
                add(rect(xx+.8,yy-1.4,1,1.5,'#be8873'))
                if k%3: add(line(xx+1,yy+2,xx+4,yy+2,'#ebbd91',.5))
        # One continuous train, with a curved nose and lit coach windows.
        add(path('M0 49 Q1 46 5 46 H160 Q168 46 172 49 L179 55 V58 H0Z','#774f4b'))
        add(line(0,47.2,165,47.2,'#f4c58d',.4))
        for k in range(32):
            xx=1.5+5.1*k
            add(rect(xx,48.3,3.7,3.3,'#edbb80'))
            add(line(xx+2.5,48.3,xx+2.5,51.6,'#936457',.33))
            if k%5==0:add(line(xx-.7,48,xx-.7,57,'#be8773',.27))
        add(path('M164 48 l5 1 6 4 h-9z','#c8ac8c'));add(rect(174,54,3,1.1,'#ffdf93'))
        for yy in (54.4,55.4):add(line(0,yy,173,yy,'#cca286',.45))
        for yy in (59,61,63,65,67):add(line(0,yy,180,yy-2.7,'#92655d',.6))
        # Compose the station signs last so even the train paint cannot cover the lettering.
        for x,ending in zip(CENTRES,ENDINGS):
            add(rect(x-.16,50.6,18.3,7.15,'#f9dfa9'))
            add(txt(x+1,55.6,3.17,ending,'#382e33'))
    return ''.join(parts)

def plate(i, prefix='p'):
    d=outline(i); cid=f'{prefix}_clip{i}'
    return (f'<defs><clipPath id="{cid}"><path d="{d}" clip-rule="evenodd"/></clipPath></defs>'
            +path(d,INK[i],'fill-rule="evenodd"')
            +f'<g clip-path="url(#{cid})">{scenery(i)}</g>')
