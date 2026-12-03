"""Hand-drawn elevations, work gestures, and objects. Viewbox units: five per mm."""
from html import escape
from math import sin, cos, pi
from random import Random
from stories import LEAVES

INK = "#243b45"
DARK = "#192f39"
PAPER = "#f9edd4"
OCHRE = "#eab662"
PEACH = "#d48261"
BLUE = "#78999b"
PALE = "#b2c0ac"
TONES = ["#526f76", "#586c77", "#4d7374", "#617577", "#576b77", "#678083"]
SERIF = "Noto Serif CJK SC,Songti SC,serif"
SANS = "Noto Sans CJK SC,Microsoft YaHei,sans-serif"

def rect(x,y,w,h,fill,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'
def path(d,fill='none',stroke='none',w=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
def line(x,y,X,Y,color,w=1):
    return path(f'M{x} {y}L{X} {Y}',stroke=color,w=w)
def circ(x,y,r,fill,stroke='none',w=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'
def txt(x,y,s,size,color=INK,font=SERIF,extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}" {extra}>{escape(s)}</text>'
def window(x,y,w,h,lit,blinds=False):
    base=rect(x-6,y-6,w+12,h+12,DARK)+rect(x,y,w,h,lit)
    if blinds:
        for j in range(5,int(h),9): base+=line(x,y+j,x+w,y+j-3,INK,3)
    else: base+=line(x+w*.5,y,x+w*.5,y+h,INK,4)+line(x,y+h*.54,x+w,y+h*.54,INK,3)
    return base+rect(x-9,y+h+3,w+18,5,PALE)
def sky(i):
    rng=Random(816+i); s=rect(0,0,570,225,TONES[i])
    for _ in range(44):
        x,y=rng.randrange(570),rng.randrange(5,110)
        s+=line(x,y,x+rng.randrange(2,13),y,PAPER if x%7==0 else BLUE,.8)
    s+=circ(458,39,15,[OCHRE,PALE,BLUE,PAPER,PEACH,PALE][i])
    # Distant parapets and the party walls frame each different shop.
    s+=path('M0 94h46V70h33v15h45v-25h14v12h20v29h274V77h37V64h31v22h35V65h35v160H0Z',INK)
    for x in (28,54,76,100,491,515,538): s+=rect(x,101,6,11,BLUE)
    if i==0:
        s+=path('M76 217V94l40-28h272l52 27v124Z',BLUE,INK,4)+path('M60 95l52-36h283l62 35Z',INK)
        for x in (116,211,306): s+=window(x,110,62,79,OCHRE,True)
        s+=path('M126 59V33h16v24M329 60V24h23v35',DARK)
    elif i==1:
        s+=path('M155 219V95h55V55l71-46 68 46v41h53v123Z',BLUE,INK,5)
        s+=circ(281,74,41,INK)+circ(281,74,34,PAPER)
        for n in range(12):
            a=n*pi/6;s+=line(281+27*cos(a),74+27*sin(a),281+31*cos(a),74+31*sin(a),INK,2)
        s+=path('M260 68l21 6 6-21',stroke=INK,w=4)
        for x in (189,256,323):s+=window(x,133,47,50,OCHRE)
    elif i==2:
        s+=rect(60,102,128,114,BLUE)+rect(367,91,140,125,PALE)
        s+=window(83,126,72,62,OCHRE)+window(390,115,84,66,INK,True)
        s+=path('M82 43Q270 108 478 37M35 29Q230 69 517 20',stroke=DARK,w=3)
        for x,y,c in [(167,61,OCHRE),(236,68,PAPER),(309,67,PEACH)]:
            s+=path(f'M{x} {y}l14 2 7 10 7-9 17 1 10 26-13 3-5-9-1 42-39-3 4-39-8 8-9-6Z',c,INK,2)
        for x in range(20,550,22):s+=line(x,7,x-6,18,PALE,.9)
    elif i==3:
        s+=path('M75 216v-69l88-36v16l86-36v15l87-36v39h92v107Z',BLUE,INK,3)
        for x in (123,234,335):
            s+=rect(x,137,62,51,DARK)
            for u in (7,25,43):s+=rect(x+u,144,10,34,OCHRE)
        for x,h in ((152,71),(266,53),(375,88)):
            s+=rect(x,h,15,60,INK)+rect(x-4,h-4,23,6,PEACH)+path(f'M{x+6} {h-7}q23-16-2-23t6-29',stroke=PALE,w=4)
    elif i==4:
        s+=rect(104,105,336,113,BLUE)+window(136,132,95,57,OCHRE,True)+window(295,132,110,57,INK)
        s+=path('M140 111V48m248 60V48',stroke=DARK,w=5)+rect(127,25,276,65,DARK)
        s+=rect(135,32,260,49,'none',f'stroke="{PEACH}" stroke-width="2"')+txt(157,69,'银 盐 照 相',31,OCHRE)
        s+=path('M45 59Q176 20 265 26m137 37q55 16 119 5',stroke=INK,w=2)
    else:
        s+=rect(87,142,379,76,BLUE)+window(121,159,58,33,OCHRE)+window(363,159,61,34,INK)
        for x,y,h in [(139,87,48),(211,72,63),(296,64,71),(383,82,53)]:
            s+=rect(x-14,130,29,16,PEACH)+path(f'M{x} 132q8-{h//2} 0-{h}',stroke=DARK,w=3)
            for n in range(3):
                Y=108-n*14;s+=path(f'M{x+2} {Y}q-20 0-24-18 20 0 24 18q3-18 19-24 3 18-19 24Z',PALE)
        s+=path('M84 122h385m-385 16h385',stroke=INK,w=5)
        for x in range(94,467,23):s+=line(x,123,x,140,INK,3)
        s+=path('M0 32Q203 59 570 15',stroke=INK,w=3)
    return s
def worker(i):
    # Six different silhouettes on a lit counter, with custom hand/tool contact.
    s=rect(0,0,570,225,TONES[i])+rect(52,17,458,187,INK)+rect(70,32,422,148,[OCHRE,PALE,'#cad2b9','#e2ab76','#d49478','#bbbd9b'][i])
    for x in (83,103,452,470):s+=line(x,36,x,172,INK,1)
    for x in range(75,490,12):s+=line(x,37,x+2,46,BLUE,1)
    # Counter detail behind the figure.
    if i==0:
        for x,h in ((102,27),(141,19),(180,35),(395,42),(430,28)):
            s+=rect(x,151-h,19,h,TONES[i])+rect(x+4,145-h,11,8,INK)+line(x+5,152-h,x+5,145,PAPER,2)
        s+=path('M327 140h32l-7-20-1-24-7-6-7 6 1 21Z',PEACH,INK,3)+circ(345,112,5,PAPER)
    elif i==1:
        for x,y,r in [(110,66,16),(178,65,19),(396,70,23),(437,111,13)]:
            s+=circ(x,y,r,PAPER,INK,4)+path(f'M{x} {y-r+6}v{r-6}l8 4',stroke=INK)
        s+=circ(348,143,12,PAPER,INK,4)+path('M348 143l3-7',stroke=INK)
    elif i==2:
        for x,c in [(115,BLUE),(141,PEACH),(167,INK)]:s+=rect(x,105,16,44,c)+rect(x-3,101,22,6,INK)
        s+=path('M323 137v-35q0-15 18-15h31q14 0 14 15v29h-13v-24h-25v29Zm-7 1h80v5h-80Z',DARK)+circ(384,94,11,PEACH,INK,3)
    elif i==3:
        for x in (109,151,368,407):s+=path(f'M{x} 139q-2-26 16-29 20-2 23 29Z',PAPER,INK,2)+line(x+9,125,x+15,116,PEACH,2)
        s+=rect(96,143,93,5,DARK)+rect(359,143,97,5,DARK)
    elif i==4:
        s+=path('M84 54Q279 93 467 42',stroke=DARK)
        for x,y,angle in [(126,59,-8),(176,66,5),(354,60,-4),(412,51,6)]:
            s+=f'<g transform="rotate({angle} {x} {y})">'+rect(x,y,28,34,PAPER)+rect(x+3,y+3,22,23,INK)+circ(x+15,y+12,4,BLUE)+'</g>'
    else:
        for x in (122,170,383,421):
            s+=path(f'M{x} 141l4-34h14l5 34Z',BLUE,INK,2)+path(f'M{x+11} 105q-4-24 3-37',stroke=INK,w=2)
            for u,v in ((0,0),(-5,1),(3,-5)):s+=circ(x+15+u,69+v,4,PEACH)
    poses=[(263,77,False),(278,95,True),(256,78,False),(265,73,False),(244,83,False),(257,87,True)]
    x,y,lean=poses[i]
    s+=path(f'M{x-31} 147q-2-43 10-55l19-9 17 8 17 53Z',DARK)+circ(x,y,16,PEACH,INK,2)+path(f'M{x-16} {y+1}q-7-24 14-24 15-2 20 13l-14 2-8 12Z',INK)
    if i==0:s+=path('M255 112l30 14 43-11',stroke=INK,w=11)+path('M324 115l13-3',stroke=PEACH,w=6)
    if i==1:s+=path('M267 112l32 21 38 7m-50-32 14 9 5-18',stroke=INK,w=10)
    if i==2:s+=path('M253 113l29 21 34-4m-60-26 35 8 23 3',stroke=INK,w=9)+path('M307 128q17 7 22-11',stroke=PAPER,w=2)
    if i==3:s+=path('M249 107l-14 21-34 3m75-24 16 11 40-3',stroke=INK,w=10)+path('M200 131q74 19 133-17l-8 28-106 7Z',PAPER,INK,2)
    if i==4:s+=path('M251 110l32-8 20-30m-61 38 36 8 33-20',stroke=INK,w=10)+rect(300,74,30,30,PAPER)+path('M306 97q5-17 10-17l9 17Z',INK)
    if i==5:s+=path('M253 113l23 13 33-10m-35-6 17-15 19 5',stroke=INK,w=10)+path('M308 100l24-2 8 14-16 13-15-11Z',BLUE,INK,3)+path('M337 111q15 3 14 22',stroke=PAPER,w=3)
    s+=rect(53,150,457,9,DARK)+rect(54,159,455,50,BLUE)
    for x in range(65,500,17):s+=line(x,166,x,202,INK,1.3)
    s+=rect(52,194,458,14,INK)
    return s
def ground(i):
    rng=Random(414+i);s=rect(0,0,570,225,TONES[i])+rect(0,16,570,191,INK)
    s+=path('M0 73l570-22v161H0Z',BLUE)+path('M0 122l570-24m-570 79 570-24',stroke=INK,w=3)
    for x in range(-60,600,94):
        s+=line(x,120,x+28,76,INK,2)+line(x+35,173,x+65,119,INK,2)+line(x+4,212,x+23,176,INK,1.6)
    for _ in range(90):
        x,y=rng.randrange(35,530),rng.randrange(88,204)
        s+=line(x,y,x+rng.randrange(2,10),y-1,PALE,1)
    # Distinct object drawings, deliberately larger than a find-the-object puzzle.
    if i==0:
        s+=path('M231 79q47-18 100-6l-9 82q-39 21-81 0Z',PEACH,INK,4)+path('M230 80q46 18 101-7-52-21-101 7Z',DARK,INK,3)+path('M265 76q19 9 41-3-9 15-35 12Z',OCHRE)+path('M243 89q-20-58 36-62 45-3 46 48',stroke=INK,w=4)+path('M244 137q32 13 75-3',stroke=INK,w=2)
    elif i==1:
        p=[]
        for k in range(56):
            a=2*pi*k/56;r=55 if k%4 in (1,2) else 44;p.append((277+r*cos(a),122+r*.73*sin(a)))
        s+=path('M'+' L'.join(f'{x:.2f} {y:.2f}' for x,y in p)+'Z',OCHRE,INK,4)+circ(277,121,22,INK)+circ(277,121,9,BLUE)
        s+=path('M168 152l37-11 14 7 20-8m82-25 39 4 13-8 48 4',stroke=DARK,w=3)
    elif i==2:
        s+=path('M162 143q81-42 192-16t63 19q-96 31-255-3Z',TONES[i])+circ(287,125,41,PEACH,INK,4)+circ(287,125,33,'none',OCHRE,2)
        for x,y in ((278,117),(295,117),(278,134),(295,134)):s+=circ(x,y,4,INK)
        s+=path('M278 117l17 17m0-17-17 17M176 151q50 8 74 0',stroke=PAPER,w=2)
    elif i==3:
        s+=path('M222 80l38-11 63 14 24 68-47 15-68-16Z',OCHRE,INK,4)+path('M222 80l22 9 17-15 59 11-21 12 1 68-67-15Z',PEACH,INK,3)+path('M244 91l-2 38 13 13m44-46 20-10 21 60',stroke=INK,w=2)
    elif i==4:
        s+=path('M205 137q16-20 55-11m68-2q51-19 56 0t-34 23',stroke=PALE,w=2)+circ(288,126,44,DARK,INK,3)+circ(288,123,36,'none',BLUE,3)+rect(260,118,14,12,BLUE)+rect(302,118,14,12,BLUE)
        for x,y in [(273,108),(287,134),(299,101)]:s+=circ(x,y,3,PAPER)
    else:
        s+=path('M201 105l113-11 33 53-120 14Z',DARK,INK,3)
        for x in range(211,306,13):s+=line(x,111,x+19,148,BLUE,5)
        s+=path('M256 120q30-42 67-47 1 41-44 57-15 4-23-10Z',PEACH,INK,3)+path('M243 144l67-57m-34 27 2-15m13 3 12 1',stroke=INK,w=2)
    return s

def artwork(b,i):
    s=[sky,worker,ground][b](i)
    # Same jamb and lintel endpoint pigment on every leaf and both mating faces.
    for x in (15,555):
        s+=rect(x-5,0,10,225,DARK)+rect(x-2,0,2,225,PALE)
    for y in (0,219):
        s+=rect(0,y,570,6,INK)+rect(13,y,2,6,PALE)+rect(553,y,2,6,PALE)
    return s
def band(b,i):
    name,*_=LEAVES[i]
    s='<svg x="0" y="0" width="570" height="225" viewBox="0 0 570 225" overflow="hidden">'+artwork(b,i)+'</svg>'+rect(570,0,330,225,PAPER)
    for y in (0,224):s+=line(570,y,900,y,'#c8bfa7',1)
    s+=txt(598,42,['屋 上','柜 台','路 面'][b],16,'#77563e',SANS)
    s+=txt(870,42,f'0{i+1} / 06',14,INK,'monospace','text-anchor="end"')+line(598,57,870,57,'#bead92')
    phrase=LEAVES[i][b+1];s+=txt(598,121,phrase,18.5,INK,SERIF)
    s+=txt(598,186,name+'　·　'+LEAVES[i][b+4],14,'#5b675e',SANS)
    return s
def svg(s,w='100%',h='100%',vb='0 0 900 225'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}">{s}</svg>'
