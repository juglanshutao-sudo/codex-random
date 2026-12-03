"""Compile original poses into self-contained printable geometry and offline assets."""
import json
import re
from xml.etree import ElementTree as ET
from pathlib import Path
from art import *

ROOT=Path(__file__).resolve().parent.parent
SCALE=.165
WIDTH=160*SCALE
HEIGHT=148*SCALE
NS='xmlns="http://www.w3.org/2000/svg"'
def ring(r,c,w=.35):
    return f'<circle r="{r}" fill="none" stroke="{c}" stroke-width="{w}"/>'

def hub(c):
    accent=COLORS[c]
    s=circle(0,0,38,INK)+ring(37.1,IVORY,.3)+ring(33,MINT,.5)
    for k in range(72):
        s+=wrap(path('M0 -34.5v-1.2',stroke=IVORY,width=.35 if k%3 else .7),f'rotate({k*5})')
    # Winged letter, box marks and cancellation arcs.
    s+=wrap(path('M-9 -4q-8 -1-16 -8 3 6 10 10-5 0-9 -3 4 6 13 8m20-7q8-1 16-8-3 6-10 10 5 0 9-3-4 6-13 8',accent,accent,.65)+envelope(0,0,-6,.61),'translate(0 -8)')
    s+=label(0,9,'NIGHT POST',5.8,IVORY)+label(0,15.6,'OPTICAL EDITIONS',2.3,accent)
    s+=path('M-11 19h6m10 0h6',stroke=IVORY,width=.4)+label(0,20,ROMAN[c],3,IVORY)
    return s

def wheel(c):
    accent=COLORS[c]
    s=circle(0,0,90,INK)+circle(0,0,86.5,IVORY)+ring(84.8,INK,.4)+ring(80.7,INK,.4)+circle(0,0,48,accent)+ring(47.3,INK,.5)+ring(46,IVORY,.5)
    for k in range(12):
        radial=path('M-1 -48.5l1-1.8 1 1.8-1 2Z',INK,'none')+path('M0 -81v3.2',stroke=INK,width=.55)
        radial+=label(0,-41.2,f'{k+1:02}',3.4,INK)
        radial+=path('M-15.9 -75.9L-11.3 -50.6m26.8 -25.3L11 -50.6',stroke=INK,width=.3)
        radial+=path('M-12.9 -77.7h25.8m-25.5 25.4h25.2',stroke=INK,width=.54)
        tile=f'<svg x="{-WIDTH/2}" y="{-65-HEIGHT/2}" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 160 148" overflow="hidden">{frame(c,k)}</svg>'
        radial+=f'<g class="mirror-art" transform="scale(-1 1)">{tile}</g>'
        s+=f'<g class="sector" data-pose="{k+1}" transform="rotate({-30*k})">{radial}</g>'
        # Real open-to-the-edge notches. Light fill represents discarded material.
        s+=f'<g class="slit" transform="rotate({-30*k})"><path d="M-.65 -90.05H.65V-81.7H-.65Z" fill="#fff" stroke="{INK}" stroke-width=".15"/></g>'
        s+=wrap(path('M0 -41l1.3-2L0-45l-1.3 2z',INK,'none'),f'rotate({k*30+15})')
    s+=hub(c)+circle(0,0,1.4,IVORY)+ring(1.4,INK,.2)+path('M-2.1 0h4.2M0-2.1v4.2',stroke=INK,width=.22)+ring(90,INK,.22)
    return s

def page(c,w):
    txt=lambda x,y,t,size=3,color=INK:label(x,y,t,size,color,'start')
    top=txt(16,18,'NIGHT POST   /   OPTICAL EDITIONS',3.3)+txt(16,30,f'{ROMAN[c]}. {NAMES[c]}',8.2)
    top+=txt(16,38,'THE THIRD SHIFT     |     MIRROR PLATE     |     12 DRAWINGS',3)
    bottom=txt(16,238,'CUT & SCREEN',4.2)+txt(16,246,'Print at 100% on stiff matte stock. Check the 50 mm rule below.')
    bottom+=txt(16,252,'Cut the outer circle and remove the 12 white rim notches. Pierce the center mark.')
    bottom+=txt(16,258,'Mount loosely on an axle. Face the print toward a mirror in steady light.')
    bottom+=txt(16,264,'Look through a rim notch at the reflected pictures. Turn counterclockwise from the back.')
    bottom+=txt(16,281,'50 mm',2.7)+path('M16 273v3m0-1.5h50m0-1.5v3',stroke=INK,width=.3)
    # The index survives as a reading guide in the sheet's lower-right margin.
    bottom+=txt(83,275,'FOLLOW THE SEAL  /  RIM INDEX',2.8)
    cues=[[(4,'Reach'),(8,'Release'),(11,'Empty hand')],[(4,'Catch'),(8,'Wrong chute'),(9,'Slip')],[(4,'Unfold'),(7,'Flight'),(9,'Tumble')]][c]
    for j,(k,caption) in enumerate(cues):
        bottom+=txt(83+j*38,282,f'{k+1:02}  {caption}',2.8)
    return f'<svg {NS} width="210mm" height="297mm" viewBox="0 0 210 297"><title>{NAMES[c]} | mirrored 180 mm print plate</title>{top}<g id="physical-disc" transform="translate(105 137)">{w}</g>{bottom}</svg>'

def seal_position(c,k):
    # Read the very same group's printed transform. The red wax circle's
    # local center is (0,1), so its center is not the paper's origin.
    tree=ET.fromstring('<g>'+frame(c,k)+'</g>')
    letter=tree.find(".//g[@class='envelope']")
    if letter is None:
        return None
    x,y,angle,scale=map(float,re.findall(r'-?[0-9]+(?:\.[0-9]+)?',letter.get('transform')))
    wax=next(n for n in letter.findall('circle') if n.get('fill')==RED)
    dx,dy=float(wax.get('cx'))*scale,float(wax.get('cy'))*scale
    a=radians(angle)
    return [round(x+dx*cos(a)-dy*sin(a),4),round(y+dx*sin(a)+dy*cos(a),4)]

if __name__=='__main__':
    wheels=[wheel(c) for c in range(3)]
    data={'wheels':wheels,'beats':BEATS,'names':NAMES,'cn':CN,'routes':ROUTES,'roman':ROMAN,'traces':[[seal_position(c,k) for k in range(12)] for c in range(3)]}
    (ROOT/'plates.js').write_text('const PLATES = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
    for c,w in enumerate(wheels):
        (ROOT/'editions'/f'plate-{c+1}.svg').write_text(page(c,w))
    panels=''
    for c in range(3):
        panels+=label(30,53+c*290,ROMAN[c]+'   /   '+NAMES[c].upper(),23,IVORY,'start')
        for i in range(12):
            x=30+(i%6)*184; y=70+c*290+(i//6)*120
            s=f'<svg x="{x}" y="{y}" width="111" height="102.675" viewBox="0 0 160 148">{frame(c,i)}</svg>'
            clip_id=f'contact-clip-{c}-{i}'
            s=f'<defs><clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="111" height="102.675"/></clipPath></defs><g clip-path="url(#{clip_id})">{s}</g>'
            panels+=s+label(x+120,y+22,f'{i+1:02}',16,COLORS[c],'start')
    (ROOT/'editions'/'contact.svg').write_text(f'<svg {NS} viewBox="0 0 1140 895" width="1140" height="895">{rect(0,0,1140,895,INK)}{panels}</svg>')
