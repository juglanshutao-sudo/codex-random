"""Original vector plates, character cut-outs and animated props. SVG world units."""
import math, random
from html import escape
from motion import SHOTS, angle as spin_phase

INK='#172639'
MID='#354353'
PAPER='#e8d6ac'
RING='#70d8b8'
MARK='#ff7446'
TAU=2*math.pi

def n(v): return f'{v:.3f}' if isinstance(v,float) else str(v)
def attrs(parts): return ' '.join(f'{k}="{n(v)}"' for k,v in parts.items())
def rect(x,y,w,h,c,rx=0):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}" fill="{c}"/>'
def circ(x,y,r,c):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{c}"/>'
def ellipse(x,y,rx,ry,c):
    return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="{c}"/>'
def path(d,c='none',line='none',sw=1):
    return f'<path d="{d}" fill="{c}" stroke="{line}" stroke-width="{n(sw)}" stroke-linecap="round" stroke-linejoin="round"/>'
def line(x,y,x2,y2,c,w=1):return path(f'M{n(x)} {n(y)}L{n(x2)} {n(y2)}','none',c,w)
def group(content,transform='',opacity=1):
    return f'<g transform="{transform}" opacity="{n(opacity)}">{content}</g>'
def tr(x,y,s=1):return f'translate({n(x)} {n(y)}) scale({n(s)})'
def text(x,y,s,size,c=PAPER,face='Noto Sans CJK SC',weight=700,space=0):
    return f'<text x="{n(x)}" y="{n(y)}" fill="{c}" font-family="{face}" font-weight="{weight}" font-size="{n(size)}" letter-spacing="{n(space)}">{escape(s)}</text>'
def streaks(x,y,w,h,seed,amount,col):
    r=random.Random(seed)
    return ''.join(line(u:=x+r.random()*w,v:=y+r.random()*h,u+r.uniform(1,5),v-r.uniform(0,.8),col,r.uniform(.2,.6)) for _ in range(amount))
DEFS='''<defs>
<linearGradient id="night" x2=".95" y2=".5" gradientUnits="objectBoundingBox"><stop stop-color="#242b47"/><stop offset=".58" stop-color="#705267"/><stop offset="1" stop-color="#cf886e"/></linearGradient>
<linearGradient id="horizon" x2="0" y2="1"><stop stop-color="#37374f"/><stop offset=".53" stop-color="#8a6573"/><stop offset="1" stop-color="#efb985"/></linearGradient>
<linearGradient id="glass" x2=".8" y2="1"><stop stop-color="#8db4a9"/><stop offset=".4" stop-color="#708f92"/><stop offset="1" stop-color="#354855"/></linearGradient>
<linearGradient id="lamp" x2=".9" y2=".6"><stop stop-color="#ffeac1"/><stop offset=".55" stop-color="#e1ba68"/><stop offset="1" stop-color="#b67f47"/></linearGradient>
<pattern id="weave" patternUnits="userSpaceOnUse" width="4" height="4"><path d="M-1 1L1 -1M0 4L4 0M3 5L5 3" fill="none" stroke="#102c3f" stroke-width=".44" opacity=".44"/></pattern>
<pattern id="brick" patternUnits="userSpaceOnUse" width="27" height="12"><path d="M0 0H27M0 6H27M7 0V6M20 6V12" fill="none" stroke="#493d47" stroke-width=".6" opacity=".5"/></pattern>
</defs>'''

def sky():
    r=random.Random(52)
    a=rect(-300,-200,2200,1030,'url(#horizon)')
    a+=circ(1210,241,61,'#edbb91')+circ(1226,223,53,'#ddaa8c')
    for _ in range(112):
        x,y=r.uniform(-80,1520),r.uniform(8,355)
        a+=ellipse(x,y,r.uniform(.5,1.65),.65,'#d6b2ac')
    for j,(y,col) in enumerate([(383,'#a17e83'),(420,'#806e7e'),(467,'#625b6c')]):
        x=-150
        while x<1600:
            w=r.randint(25,89); h=r.randint(8,79)
            a+=rect(x,y-h,w,h+150,col)
            if r.random()<.4:a+=rect(x+w*.3,y-h-10,w*.24,10,col)
            if j==2:
                for k in range(3,int(w)-3,10):a+=rect(x+k,y-h+7,3,5,'#bb9a87')
            x+=w+3
    a+=path('M-70 365Q266 418 531 359T1110 332T1572 294','none','#514e5c',1.8)
    a+=path('M-70 370Q266 423 531 364T1110 337T1572 299','none','#514e5c',.8)
    a+=rect(-120,604,1740,240,'#514853')+rect(-120,613,1740,5,'#b39984')
    a+=path('M-80 659L1560 630L1560 767L-80 824Z','#343847')
    for i in range(18):
        a+=path(f'M{i*100-30} 694l58 -1l-11 3l-59 1Z','#918079')
    return a+streaks(0,632,1450,168,22,400,'#a58578')

def building(x,y,w,h,base,trim):
    a=rect(x,y,w,h,base)+rect(x,y,w,h,'url(#brick)')+rect(x-4,y-6,w+8,7,INK)
    a+=rect(x-4,y-8,w+8,2.4,trim)+rect(x+4,y+2,4,h-2,trim)
    a+=rect(x-3,y+h-4,w+6,5,INK)
    return a

def washer(x,y,r):
    a=rect(x-r*1.55,y-r*1.92,r*3.09,r*3.57,'#243647',3)
    a+=rect(x-r*1.46,y-r*1.83,r*2.93,r*3.36,'#8eaaa4',2)
    a+=rect(x-r*1.40,y-r*1.77,r*2.82,r*.47,'#40595c')+rect(x-r*1.32,y-r*1.64,r*.8,r*.13,'#c9cdab')
    a+=circ(x+r*.94,y-r*1.55,r*.15,'#c7c7a8')+circ(x+r*.5,y-r*1.55,r*.045,'#e1aa6f')
    for i in range(9):a+=rect(x-r*1.27+i*r*.112,y+r*1.39,r*.07,r*.02,INK)
    return a+streaks(x-r*1.3,y-r*1.24,2.6*r,2.5*r,8,28,'#b4c7b1')

def wash_plate():
    a=building(40,365,288,243,'#486269','#92a497')+rect(63,408,244,159,'#263d49')
    a+=rect(45,371,278,32,'#243b47')+line(52,399,315,399,'#be9e7d',.8)
    a+=text(59,395,'洗 衣 房',22,'#ded5af',space=2)+text(214,387,'LAUNDRY',9,'#d3c9a1',space=1.7)+text(214,396,'ALL NIGHT  /  07',4.5,'#9fb5a7',space=.7)
    a+=rect(66,413,104,78,'url(#glass)')+path('M70 479l58-66h9l-55 66zM120 488l43-56v8l-36 48Z','#a3b8ac')
    a+=rect(118,414,2,75,'#314b52')+rect(65,452,105,2,'#314b52')
    a+=washer(282,544,19)+circ(282,544,20,INK)+circ(282,544,16,'#59777c')+circ(282,544,12,'#384f5d')
    a+=washer(223,549,27)
    a+=line(53,583,311,583,'#a2a795',2)+rect(53,592,255,11,'#465b5d')
    a+=path('M72 541l7 42h43l8-42z','#ac7b59',INK,1.4)
    for i in range(8):a+=line(77+i*6.5,546,79+i*5.6,578,'#664f4c',.8)
    for j in range(4):a+=line(76,550+j*8,126,550+j*8,'#d5aa76',1.0)
    return a

def guard_plate():
    a=building(413,423,201,181,'#5a5e62','#b5a28c')
    a+=rect(419,432,187,30,'#333d50')+text(433,454,'值 夜',19,'#e7c6a0',space=3)+text(531,451,'NIGHT GATE',7,'#d8bea0',space=.65)
    a+=rect(426,470,161,98,'#29364b')+rect(432,475,146,84,'#434c60')
    a+=path('M433 558l48-83h17l-53 83zM512 558l43-83h6l-43 83z','#586071')
    a+=rect(502,471,3,91,'#29394b')+rect(415,570,190,7,INK)
    a+=rect(369,526,9,78,'#7e827b')+circ(374,530,9,'#283c49')
    a+=path('M372 524l53-51l4 4l-53 54Z','#e5c995')
    for i in range(5):a+=path(f'M{378+i*10} {520-i*10}l5 -5l4 4l-5 5Z','#a4615b')
    a+=rect(598,462,6,144,'#464350')+rect(616,469,4,137,'#504956')
    a+=path('M613 479h53v-17h-53z','#e0bc81',INK,1)+text(620,473,'GATE 2',6,INK,space=.6)
    return a

def cook_plate():
    a=building(682,398,167,201,'#a27265','#dbaf80')+rect(702,426,115,79,'#534951')
    for i in range(4):a+=rect(704+i*28,431,20,30,'#cbad8b')+rect(706+i*28,467,18,30,'#8c8b82')
    a+=path('M693 465l42-35h187l41 35z','#e7bd88',INK,2)
    for i in range(7):
        u=711+i*35
        a+=path(f'M{u} 465l19-35h16l-8 35z','#a95047')
    for i in range(12):
        u=691+i*22.5
        a+=path(f'M{u} 464h22.5v7q-10 13-22.5 0z','#b9634d' if i%2 else '#efc593',INK,.8)
    a+=rect(704,474,4,128,INK)+rect(943,474,4,128,INK)
    a+=rect(916,477,21,45,'#f1d5a3')+text(920,494,'早',14,INK)+text(920,511,'点',14,INK)
    a+=rect(705,561,236,40,'#a35849')+rect(705,561,236,40,'url(#weave)')+rect(700,555,245,8,'#d4a77b')
    a+=text(731,586,'晨 记',17,'#edc995',space=1)+text(883,587,'03',16,'#eec38b')
    for x in [719,926]:a+=circ(x,605,7,INK)+circ(x,605,3,'#8d8376')
    a+=path('M849 546q22 15 44 0l-4 9h-36z','#4a444b')+ellipse(871,545,24,4,'#b79b83')
    a+=rect(793,545,17,10,'#c4b995')+rect(795,543,13,2,'#f2cfa1')
    return a

def bus_plate(dx):
    a=path('M1007 541q5-36 26-40l274-9q43-1 51 17l16 39v41q0 17-15 17h-350q-10-1-10-15z','#dab783',INK,2)
    a+=path('M1003 547l367-9l4 14v39q0 15-15 15h-350q-10-1-10-15z','#4b797d')
    a+=path('M1000 571l374-7v5l-374 7z','#dbac76')
    for i in range(5):
        x=1022+i*42;a+=rect(x,510-i*.9,37,37,'#344c5c',3)+path(f'M{x+2} {514-i*.9}h30l-17 26h-14z','#627a7e')
        a+=line(x+21,512-i*.9,x+21,546-i*.9,'#a6a997',1.8)
    a+=path('M1241 505h54v40h-54z','#324959')+path('M1286 501q42-4 54 3l19 39l-73 5z','#dccbad')
    a+=rect(1286,505,2,41,'#5b6468')+rect(1211,553,32,49,'#354d59')
    a+=rect(1214,555,12,33,'#879b94')+rect(1229,555,11,33,'#879b94')
    a+=text(1071,567,'首 班',10,'#ead7a4',space=.5)+text(1030,591,'01',17,'#e2cc9a',face='DejaVu Serif')+text(1106,588,'RIVER LINE',5.4,'#e3c597',space=1)
    a+=circ(1074,600,21,'#25343e')+circ(1074,600,14,'#968e76')+circ(1074,600,9,'#4c5961')
    a+=circ(1312,600,27,'#27333e')+rect(1357,552,12,5,'#ead19d',2)+rect(1363,579,9,3,'#b96452')
    for i in range(5):a+=rect(1008+i*4,556,2,8,'#354b55')
    return group(a,tr(dx,0))

def arm(x0,y0,x1,y1,x2,y2,cloth,skin,width=9):
    d=f'M{x0} {y0}Q{x1} {y1} {x2} {y2}'
    return path(d,'none',INK,width+1.8)+path(d,'none',cloth,width)+ellipse(x2,y2,3.8,3.3,skin)+line(x2+1,y2+1,x2+3,y2,INK,.45)

def worker(role,t,x,y,scale=1):
    """Three-quarter profile articulated around shoulders, wrists, cap and brow."""
    k=SHOTS.index(next(s for s in SHOTS if s['id']==role))
    skin=['#d49a7c','#ad7f69','#d8a276','#bc8a72'][k]
    shadow=['#b47165','#875e57','#b07860','#97695c'][k]
    jacket=['#6e9591','#465e78','#bd7758','#536978'][k]
    light=['#aec6aa','#77899a','#e0a375','#899a96'][k]
    breath=math.sin(t*2 + k)*.55
    a=path('M-14 -35l-1 26l-3 8h13l3-29l6 29h12l-4-36Z','#263a48',INK,1.4)
    a+=path('M-17 -3l11 1v4h-16q-1-4 5-5zM5 -3l9 1l6 3v2h-16z','#172d3c')
    b=path('M-10 -67Q-17 -65-18 -56l-2 21l8 4l28-2l-1-24q-1-9-11-11z',jacket,INK,1.2)
    b+=path('M-18 -53l6-8l5 26l-12 1z','url(#weave)')+path('M-9 -68l7 10l6-10z','#e8c49a',INK,.7)
    b+=path('M-3 -64l4 4l-2 8l-3-8z',light)
    if k==2:
        b+=path('M-10 -62l5 11h8l7-10l3 1l-4 14l5 23h-27l6-25l-5-13z','#e9cba0',INK,.8)
        b+=path('M-6 -39h15q-2 9-12 7z','#c4a38c')
    elif k==0:
        b+=path('M-10 -64l3 2l1 20l17-1l-1 4l-18 1z','#d7c4a1')
        b+=line(-16,-36,10,-36,light,1.4)
    else:
        b+=path('M-12 -60l6-2l1 2l-6 2z','#d0b17d')+path('M5 -52h7v4l-3 2l-4-2z',light,INK,.5)
    b+=path('M-4 -74l-1 9l6 3l4-8z',shadow,INK,.7)
    head=path('M-10 -83q0-12 12-12q12-1 13 12l-1 4l3 4l-4 1q-1 8-9 8l-9-6z',skin,INK,1.1)
    head+=path('M-10 -82q3-3 6 2l1 6l-4-1l-3-4z',shadow)
    head+=path('M-6 -84q-3-3-4 0t4 6','none',INK,.7)
    head+=path('M5 -83q3-2 6-1','none',INK,.9)+circ(9,-81,1.1,INK)
    head+=path('M9 -73q2 1 4-1','none',INK,.65)
    if k==0:
        head+=path('M-12 -80q-7-15 3-19q15-6 23 8q-4 3-14 1l-5 11l-4-4z','#353944',INK,1)
        head+=path('M-12-90q13-11 24-1l2 3q-13-9-26 1z','#c97969')+ellipse(-12,-85,6,8,'#373a44')
    elif k==1:
        head+=path('M-12 -88l-2-6q8-10 23-4l4 8l9 2q-5 4-18 1z','#354961',INK,1)
        head+=path('M-11 -89l21-4l2 4l-22 4z','#849091')+circ(5,-92,2,'#e3bd78')
        head+=path('M7 -76q5-2 8 0l-1 1l-7 1z',INK)
    elif k==2:
        head+=path('M-13 -83q-3-15 7-18q11-5 19 6l3 7q-11-5-22 2l-4 8z','#e7cda9',INK,1)
        head+=path('M-11 -86q9-8 25-4','none','#9f8a80',1.2)+path('M-11 -86l-8 4l6 9l4-11z','#ebcba1',INK,.7)
    else:
        head+=path('M-16 -86q0-14 12-15q15-2 21 8l11 2l-4 5l-21-2l-13 8z','#293749',INK,1)
        head+=path('M-13 -90q13-6 30-1','none','#d97755',3.2)
        b+=path('M-10 -68q9 3 20-1l-4 8l-7 3l-10 16l-4-2l4-19z','#d76f46',INK,.7)
    b+=group(head,f'rotate({n(1.8*math.sin(t*.9+k))} 0 -68)')
    beat=math.sin(t*1.4+k)
    if k==0:
        b+=arm(-13,-57,-19,-41,-3+beat*2,-41+beat*2,jacket,skin)
        b+=path(f'M-12 -39q12 -5 22 -2l9 {2+beat*2}l-3 5l-26-1z','#e8d7b0',INK,.7)
        b+=arm(9,-57,22,-48,11+beat*3,-40+beat,light,skin,7)
    elif k==1:
        b+=arm(-13,-54,-13,-43,-3,-43,jacket,skin)
        b+=arm(10,-56,17,-43,27+beat*2,-52+beat*3,light,skin)
    elif k==2:
        b+=arm(-12,-55,-23,-51,-26,-43-3*beat,jacket,skin,7)
        b+=path(f'M-27 {-44-3*beat}l-8 -19','none',INK,1.4)+ellipse(-35,-63-3*beat,2.7,4,'#aaa698')
        b+=arm(9,-55,16,-52,27+beat*2,-45+beat*4,light,skin,7)
    else:
        b+=arm(-11,-53,-3,-45,14,-49,jacket,skin,7)+arm(9,-54,20,-50,23,-54,light,skin,6)
    bend=(4.2*math.sin(t*1.4) if k==0 else 1.4*math.sin(t*.8+k))
    return group(a+group(b,f'translate(0 {n(breath)}) rotate({n(bend)} 0 -33)'),tr(x,y,scale))


def anchors(t):
    wob=math.sin(t*1.4+1)
    lift=math.sin(t*1.4+2)
    u=max(0,min(1,(t-38)/13))
    dx=-85+100*(u*u*(3-2*u))
    return [(223,549),(535+1.8*wob,538+2.7*wob),(848+1.6*lift,530+3.1*lift),(1312+dx,600)],dx


def turning(role,x,y,r,angle):
    deg=math.degrees(angle)
    a=circ(0,0,1.08,INK)
    if role=='wash':
        a+=circ(0,0,1.03,'#bcc2ad')+circ(0,0,.925,'#314851')+circ(0,0,.82,'#587981')
        folds=path('M-.76 -.2Q-.4 -.58 .02 -.09T.77 .06Q.68 .41 .42 .57Q.08 .44 -.18 .36T-.76 -.2Z','#d5bd99')
        folds+=path('M-.62 .39Q-.16 .44 -.10 .16T.52 -.54Q.82 -.25 .77 -.03Q.45 -.23 .17 .2T-.46 .63Z','#9a7271')
        folds+=path('M-.61 .45Q-.27 .6 .15 .3','none','#f4d9b0',.032)
        a+=group(folds,f'rotate({n(deg)})')
        a+=path('M-.61 -.42Q-.45 -.69 -.16 -.72','none','#c2d3c0',.044)
    elif role=='watch':
        a+=circ(0,0,1.035,'#9a9078')+circ(0,0,.91,'#544c4b')+circ(0,0,.82,'url(#lamp)')
        for i in range(12):
            a+=group(path('M-.044 -.34l-.085 -.38l.13 -.071z','#efd6a1'),f'rotate({n(deg+i*30)})')
        a+=circ(0,0,.35,'#be985d')+circ(0,0,.275,'#f3de98')+circ(-.08,-.09,.115,'#fff4c8')
    elif role=='cook':
        a+=circ(0,0,1.03,'#baa18a')+circ(0,0,.91,'#c4a789')+circ(0,0,.77,'#cdb597')
        relief=path('M-.71 -.24Q-.72 -.56 -.32 -.68M.26 .69Q.54 .63 .67 .40','none','#e8ceb0',.043)
        relief+=path('M.39 -.62Q.74 -.49 .75 -.12Q.69 -.37 .43 -.42L.34 -.47Z','#78584e')
        relief+=path('M.39 -.59Q.61 -.48 .66 -.33','none','#f4deb4',.034)
        relief+=ellipse(.31,-.49,.052,.044,'#775d51')
        relief+=ellipse(.04,.04,.27,.17,'#a58877')+path('M-.21 .04q0-.29 .22-.29q.23 0 .23 .28l-.10 .01q-.01-.15-.13-.15q-.11 0-.11 .15z','#4c474b')
        a+=group(relief,f'rotate({n(deg)})')
    else:
        a+=circ(0,0,1.03,'#27333e')+circ(0,0,.91,'#35414b')+circ(0,0,.72,'#9a9a86')+circ(0,0,.58,'#65787a')
        holes=''
        for i in range(8):holes+=group(ellipse(0,-.48,.104,.152,'#32454d'),f'rotate({i*45})')
        a+=group(holes,f'rotate({n(deg)})')+circ(0,0,.31,'#c6b79a')+circ(0,0,.15,'#75827c')
    a+=f'<circle cx="0" cy="0" r=".956" fill="none" stroke="{RING}" stroke-width=".023"/>'
    a+=group(path('M.795 -.047L.907 -.085Q.939 -.021 .924 .064L.838 .052Z',MARK),f'rotate({n(deg)})')
    return group(a,tr(x,y,r))


def steam(t):
    a=''
    for i in range(4):
        phase=(t*.28+i*.28)%1
        x=862+i*3+math.sin(t*.93+i)*2
        y=541-phase*26
        a+=group(path(f'M{x} {y}q-5 -5 0 -9t1 -9','none','#f2d7af',1.0),opacity=.62*math.sin(math.pi*phase))
    return a

def street_bits():
    a=path('M650 600v-145q0-25 21-29l8-1','none','#3e4554',2.8)+path('M666 429q8-14 18 0z','#474552')+ellipse(676,429,8,1.6,'#ecc98f')
    a+=rect(987,476,2.8,129,'#47525a')+rect(976,474,26,37,'#e2c59b',3)+rect(979,477,20,12,'#456772',1)
    a+=text(983,486,'01',7,'#edcea1')+path('M981 496h15m-15 3h12m-12 3h14','none','#747577',.9)
    a+=path('M345 598l28-3l12 5l-31 3z','#756a64')+rect(0,609,1450,2,'#c5ab88')
    return a

BASE=sky()+wash_plate()+guard_plate()+cook_plate()+street_bits()

def picture(shot,t,camera_vals,phase):
    positions,dx=anchors(t)
    role=shot['id']
    x,y=positions[next(i for i,s in enumerate(SHOTS) if s['id']==role)]
    sx,sy,r=camera_vals
    zoom=r/shot['world_radius']
    # Static SVG groups remain independent source plates, rendered together in one world.
    active=[]
    for i,(cx,cy) in enumerate(positions):
        if -360 < sx+(cx-x)*zoom < 1320 or t>46:
            active.append(i)
    a=BASE
    if 0 in active:
        a+=worker('wash',t,153,589,1.02)+turning('wash',*positions[0],27,phase)
    if 1 in active:
        a+=worker('watch',t,506,588,.95)
        gx,gy=positions[1];a+=path(f'M{gx-1} {gy+5}l-11 9l-4-5l10-10z','#938578',INK,1.1)
        a+=turning('watch',gx,gy,8.5,phase)
    if 2 in active:
        a+=worker('cook',t,817,582,1.04)+steam(t)+turning('cook',*positions[2],17,phase)
        a+=rect(705,561,236,40,'#a35849')+rect(705,561,236,40,'url(#weave)')+rect(700,555,245,8,'#d4a77b')
        a+=text(731,586,'晨 记',17,'#edc995',space=1)+text(883,587,'03',16,'#eec38b')
    if 3 in active:
        a+=bus_plate(dx)
        a+=f'<clipPath id="cab"><path d="M{1286+dx} 501q42-4 54 3l19 39l-73 5z"/></clipPath>'
        a+='<g clip-path="url(#cab)">'+worker('bus',t,1311+dx,596,.91)+path(f'M{1335+dx} 546q5-13 14-14','none',INK,2.6)+'</g>'
        wheel_angle=phase
        if t>48:
            stop_time=48+2.5*(1-math.exp(-(t-48)/2.5))
            wheel_angle=spin_phase(stop_time)
        a+=turning('bus',*positions[3],23,wheel_angle)
    world=group(a,f'translate({n(sx)} {n(sy)}) scale({n(zoom)}) translate({n(-x)} {n(-y)})')
    # The title is withheld until the camera has reached public space.
    if t>51:
        alpha=min(1,(t-51)/2)
        title=text(47,93,'夜班的圆',48,'#f3ddbc','Noto Serif CJK SC',700,4)
        title+=text(51,116,'T H E   R O U N D   S H I F T',10,'#e3c5aa','DejaVu Sans',500)
        world+=group(title,opacity=alpha)
    return '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">'+DEFS+world+'</svg>'
