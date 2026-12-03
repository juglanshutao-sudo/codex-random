"""The Third Shift. A three-colour postal night in 36 hand-directed poses."""
from math import cos, sin, radians
from html import escape

INK = "#152e32"
IVORY = "#f6e5bc"
RED = "#ef6847"
MINT = "#9bbfa3"
DARK = "#1d4140"
COLORS = [RED, MINT, "#e8ae55"]
NAMES = ["Letterbox", "Dead Letter Office", "Window Closed"]
CN = ["投信","分拣","无人窗口"]
ROUTES = ["Intake", "Sorting", "Return"]
ROMAN = ["I","II","III"]
BEATS = [
    ["An envelope in the cuff","The sleeve lifts","The wrist unfolds","The letter comes into view","The hand reaches","The seal nears the slot","The flap lifts","The letter catches","The fingers release","The flap falls","The hand recoils","An empty hand"],
    ["The sorter waits","A letter arrives","The sorter sights its seal","The neck stretches","The beak closes","The letter lifts","The head turns","The catch opens","The wrong chute","The letter slips","The sorter looks back","The belt comes round"],
    ["The closed window","A knock from within","The blind starts up","The gap widens","The tongue unfolds","The letter appears","The spring releases","The letter flies","Its corner catches","It tumbles out","The blind descends","The window sleeps"],
]

def path(d, fill="none", stroke=INK, width=2, **attrs):
    opt=" ".join(f'{k.replace("_","-")}="{v}"' for k,v in attrs.items())
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" {opt}/>'

def circle(x,y,r,c):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'

def rect(x,y,w,h,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'

def wrap(s,t):
    return f'<g transform="{t}">{s}</g>'

def label(x,y,content,size,fill=INK,anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="sans-serif" font-size="{size}" font-weight="700" fill="{fill}">{escape(content)}</text>'

def stars(coords):
    return ''.join(path(f'M{x-2} {y}h4m-2 -2v4',stroke=IVORY,width=.9) for x,y in coords)

def envelope(x,y,a=0,scale=1):
    paper=path('M-15 -9L15 -9L15 9L-15 9Z',IVORY,INK,1.8)
    paper+=path('M-14 -8L0 2L14 -8M-13 8L-6 1M13 8L6 1',stroke=INK,width=1.15)
    paper+=circle(0,1,3.1,RED)+path('M9 -7h4v3h-4z',RED,'none')
    return f'<g class="envelope" transform="translate({x} {y}) rotate({a}) scale({scale})">{paper}</g>' 

def skyline(offset=0):
    roof=path("M0 97V67h9v-9h7v12h6V61l8-7 8 7v16h8V52h8v-7h5v10h8v15h9V62l5-6 6 7v15h9V53h13v11h8v-9h15v17h8V46h7v13h13v45Z",DARK,'none')
    panes=''.join(rect(x, y, 2.3, 4, MINT) for x,y in [(3,71),(10,74),(27,65),(32,65),(50,59),(57,60),(62,63),(79,68),(102,61),(121,62),(145,65),(152,69)])
    return wrap(roof+panes,f'translate(0 {offset})')

def intake(f):
    # The glove bends independently from the envelope and the hinged slot.
    dx=[-16,-13,-8,-2,3,9,14,17,16,10,0,-13][f]
    lift=[6,4,2,0,-2,-3,-4,-3,0,3,5,7][f]
    curl=[0,1,2,3,5,7,9,10,8,6,2,-2][f]
    flap=[0,0,0,0,0,1,5,8,6,2,0,0][f]
    bg=rect(0,0,160,148,INK)+circle(33,30,13,IVORY)+circle(40,25,12,INK)+stars([(62,21),(10,39),(86,33),(72,44),(137,20)])+skyline()
    bg+=path('M0 111Q57 97 118 104T162 98V148H0Z',MINT,'none')
    bg+=path('M0 122Q53 110 125 120M6 128l40-7m-8 11 20-5m57 10 15-2m8-11 16-3',stroke=DARK,width=1)
    # Cast-iron box with domed roof, pillar and a hinged mouth.
    bg+=path('M110 129l31 1-3-6h-3V69h-21v55Z',RED,INK,2.5)
    bg+=path('M110 63Q110 47 124 44Q139 47 139 62l4 4v5h-37v-5Z',RED,INK,2.5)
    bg+=circle(124,43,2.6,IVORY)+path('M113 57Q124 48 135 57M108 67h34m-28 43h20m-20 4h20m-21 11h25',stroke=INK,width=1.4)
    bg+=path('M110 78h27v10h-27z',INK,'none')+rect(119,96,12,7,IVORY)+rect(121,98,8,1,INK)
    sleeve=path('M-12 86L23 78l19 13-7 22L1 123l-14 1Z',DARK,INK,2.5)
    sleeve+=path('M-2 92l19-5m-20 12 21-7m-14 18 19-6m-13 10 9-3',stroke=MINT,width=1.15)
    sleeve+=path('M27 81l13 5 8 5-9 20-13-2 5-11Z',IVORY,INK,2)+path('M34 85l5 5-9 18m10-16 3 2',stroke=RED,width=1.8)
    glove=path(f'M39 90Q49 83 57 82l{15+curl} -6q5 -1 6 2q1 3 -4 5l-9 5q10 -3 16 -2q3 1 2 4l-8 3q3 1 2 4l-10 5q-8 4 -18 2l-13 -4Z',IVORY,INK,2.2)
    glove+=path('M48 95q8-1 12-6m2 11 11-5m-16 6 9-3',stroke=DARK,width=1)
    bg+=wrap(sleeve+glove,f'translate({dx} {lift})')
    xs=[52,58,66,75,82,89,98,105,112,119,0,0]
    ys=[79,76,73,70,69,68,71,75,78,80,0,0]
    ang=[-25,-22,-18,-14,-11,-6,-2,3,5,2,0,0]
    if f<10: bg+=envelope(xs[f],ys[f],ang[f],.87 if f<8 else [.68,.28][f-8])
    bg+=path(f'M108 {78-flap}l27 -1 3 4-29 2Z',RED,INK,1.6)
    return bg

def sorting(f):
    # Jointed postal bird distinguishes a pause, bite, lift, turn and miss.
    hx=[70,72,76,84,93,98,100,100,95,85,76,71][f]
    hy=[62,61,63,70,77,70,55,50,52,58,64,63][f]
    tilt=[-8,-6,-3,6,14,4,-8,-13,-4,3,0,-5][f]
    beak=[1,2,3,8,0,0,0,5,11,7,3,1][f]
    bg=rect(0,0,160,148,MINT)
    bg+=path('M8 89V11h141v78',stroke=DARK,width=2)+path('M15 34h126m-126 9h126m-126 9h126',stroke=DARK,width=.6)
    bg+=path('M7 67l10-7h29v8H10Zm14-48h39l-7 8H15Z',DARK,'none')+label(36,25,'POST',6,IVORY)
    bg+=path('M0 98l98-14 62 7v57H0Z',INK,'none')
    for x in range(-16,165,15): bg+=path(f'M{x} 112l27-12',stroke=MINT,width=1)
    bg+=path('M87 97l41-9 20 8-40 12z',IVORY,INK,2)+path('M98 106l42-10-10 35-16 5z',RED,INK,2)+path('M111 118l11-3-2 6 5-1-9 8-7-4 5-1z',INK,'none')
    legs=path('M39 87l3 11-8 5m8-5 10 2m-1-14 3 8 7 3',stroke=IVORY,width=2)
    body=path('M14 81l16-6Q31 56 47 54q12-4 22 8l1 13Q59 95 40 90L26 86l-13 2 5-5Z',DARK,INK,2)
    body+=path('M26 77q14-18 27-13q3 9-13 17l-17 2z',IVORY,INK,1.5)+path('M32 77l15-9m-11 11 14-9m-10 10 9-5',stroke=DARK,width=1)
    neck=path(f'M51 63Q64 60 {hx-11} {hy-7}L{hx+2} {hy+7}Q70 90 52 87Z',DARK,INK,2)
    head=path('M-13 5q-3-16 10-20q11-3 16 8l1 9q-7 11-18 9Z',DARK,INK,2)
    head+=path('M-14 -9l2-7q1-5 10-6q9-1 13 7l5 3-11 2z',RED,INK,1.6)+rect(-8,-15,14,2,IVORY)
    head+=circle(5,-5,3.3,IVORY)+circle(6,-5,1.7,INK)
    head+=path('M11 -6l14 4-14 3Z',IVORY,INK,1.5)+path(f'M11 0l13 {1+beak}l-13 3Z',RED,INK,1.4)
    bg+=legs+body+neck+wrap(head,f'translate({hx} {hy}) rotate({tilt})')
    xs=[5,37,65,90,111,117,119,124,127,122,115,0]; ys=[111,105,99,94,85,72,50,46,62,84,116,0]
    if f!=11:bg+=envelope(xs[f],ys[f],[0,-4,-5,-8,-5,-8,9,18,36,58,83,0][f],.65 if f!=10 else .42)
    return bg

def closed(f):
    opening=[0,0,3,8,15,24,32,41,37,24,11,2][f]
    reach=[0,1,2,4,8,15,25,26,18,10,4,1][f]
    bg=rect(0,0,160,148,'#e8ae55')
    for y in range(12,146,12):
        bg+=path(f'M0 {y}H160',stroke=DARK,width=.7)
        for x in range((y//12%2)*11,161,24):bg+=path(f'M{x} {y}v-12',stroke=DARK,width=.6)
    bg+=path('M25 116V58a48 48 0 0 1 96 0v58Z',RED,INK,2.5)+path('M32 110V59a41 41 0 0 1 82 0v51Z',INK,INK,2.5)
    bg+=path('M51 35q23-22 46 0m-37-2q14-8 26 0',stroke=IVORY,width=1.4)+label(73,47,'03',11,IVORY)
    bg+=rect(38,53,68,48,DARK)
    blind=rect(38,52,68,46-opening,MINT)
    for y in range(55,97-opening,5):blind+=path(f'M39 {y}h66',stroke=DARK,width=.9)
    blind+=path(f'M38 {98-opening}h69',stroke=INK,width=3)
    bg+=blind
    bg+=path('M22 114l95-3 8 7-101 7z',IVORY,INK,2)+path('M23 125l100-6-2 10-92 7Z',DARK,INK,2)
    if f in range(3,11):
        bg+=path(f'M65 95l6 -6 4 5 4 -6 5 5 6 -6 {reach} 3-1 5 -{reach} -2-6 5-6 -4-5 5-5 -3z',RED,INK,1.6)
    xs=[0,0,0,0,84,95,107,122,134,135,141,0];ys=[0,0,0,0,89,85,77,66,80,104,132,0]
    if f in range(4,11):bg+=envelope(xs[f],ys[f],[0,0,0,0,-3,-9,-19,-24,-3,29,64,0][f],.45 if f==4 else .75)
    if f in (1,2,6,7):
        x,y=(116,52) if f<3 else (112,73)
        bg+=path(f'M{x} {y}l5-5m-3 10 8-2',stroke=IVORY,width=1.7)
    return bg

def frame(chapter, index):
    return [intake,sorting,closed][chapter](index)
