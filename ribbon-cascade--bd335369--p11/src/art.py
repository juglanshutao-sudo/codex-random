"""Original cut-paper-style vector illustrations. Geometry in fifths of a millimetre."""
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
INK='#292f39'; BLUE='#174ab8'; CREAM='#f9e9bd'; RED='#c55644'
NAMES=['松开的夹子','穿过晾衣绳','擦过花叶','惊起白鸽','擦过车篷','落进篮底']
HANDS=['晾衣人的手','裁缝的线','园丁的网','孩子的纸翼','卖伞人的钩','归还的另一只']
GLOVES=['木夹弹开。风从六楼带走一只蓝手套。','两根绳子接了个空。它从床单的阴影里钻出去。','一片叶尖碰到它。花盆里的土落下一粒。','鸽子先飞起来。蓝手套慢了半拍。','车篷上多了五道浅印，一道比一道短。','篮底轻轻一响。卖菜的人把它拾起来。']
STORIES=['晾衣人向楼下挥手。手指还记得木夹的弹力。','裁缝放下一圈线。线圈太轻，自己先浮起来。','园丁伸出小网。网眼接住了那粒土。','孩子折了一架纸飞机，请它去追。','卖伞人举起弯钩。钩上却挂着一根白羽。','楼下伸来另一只蓝手套。两只终于碰了碰指尖。']
def rect(x,y,w,h,c,**kw): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" '+ ' '.join(f'{k}="{v}"' for k,v in kw.items())+'/>'
def path(d,c,stroke='none',sw=1): return f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
def line(d,c=INK,sw=2):return path(d,'none',c,sw)
def circ(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def group(body,transform):return f'<g transform="{transform}">{body}</g>'
def glove(x,y,s,rot,col=BLUE):
    form=path('M -18 19 L -22 0 Q -31 -15 -28 -20 Q -24 -25 -20 -18 L -14 -11 L -18 -39 Q -18 -46 -13 -45 Q -10 -45 -9 -39 L -5 -22 L -7 -49 Q -6 -56 -2 -54 Q 1 -53 1 -48 L 4 -24 L 6 -49 Q 7 -54 11 -53 Q 15 -52 14 -47 L 13 -21 L 18 -39 Q 21 -45 24 -43 Q 28 -41 25 -34 L 20 -9 Q 20 6 11 18 L 10 29 L -18 29Z',col)
    form+=line('M-17 18 Q-5 21 12 17 M-16 23L10 22',CREAM,1.2)
    form+=line('M -12 -5 Q -8 7 -1 9 M 7 -9 Q 7 0 4 5',CREAM,1)
    return group(form,f'translate({x} {y}) rotate({rot}) scale({s})')
def hand(x,y,angle=0):
    s=path('M -90 15 L -28 -2 L -2 -15 Q 6 -21 7 -16 Q 9 -12 0 -6 L -4 -2 L 21 -12 Q 28 -13 25 -8 L 6 0 L 31 -7 Q 38 -6 33 -2 L 11 6 L 28 3 Q 34 3 30 7 L 7 15 Q -3 25 -24 22 L -87 48Z','#d99568',INK,1.2)
    s+=path('M -90 9 L -46 -3 L -34 29 L -89 53Z',INK)+line('M -49 1 L -39 27',CREAM,2)
    return group(s,f'translate({x} {y}) rotate({angle})')
def bird(x,y,s,ang=0):
    shape=path('M-36 10 Q-20 3 -18 -21 Q-6 -10 -2 -2 Q8 -17 26 -23 Q15 -4 7 4 Q19 2 22 8 L28 10 L20 12 Q10 24 -10 16 L-30 23 L-21 13Z','#f7edd0',INK,1.3)
    return group(shape+ circ(17,8,1.2,INK),f'translate({x} {y}) rotate({ang}) scale({s})')
def leaf(x,y,a,s):
    return group(path('M0 0Q-18 -25 -4 -57 Q14 -31 0 0Z','#486856')+line('M0 -4L-4 -48','#283e36'),f'translate({x} {y}) rotate({a}) scale({s})')
def scene(i,h):
    sky=['#e7ae84','#c1c5aa','#ead5aa','#9ebcc0','#edb679','#d8c29c'][i]
    body=rect(0,0,330,390,sky)
    sunx=[246,72,243,66,239,86][i]
    body+=circ(sunx,82,35,'#f8dda0')
    # Individual roof silhouettes, recessed panes and brickwork beyond the principal window.
    for j in range(5):
        x=j*79-19; y=164+((i*33+j*19)%78)
        body+=path(f'M{x} 322V{y}l26 -13h41l8 8v{336-y}Z','#9a8d78')
        for m in range(3):
            for n in range(2):body+=rect(x+11+m*20,y+16+n*22,7,12,'#736e64')
    body+=path('M0 0H330V390H0Z M31 334H299V62Q267 34 164 31Q66 32 31 62Z', '#9d5946').replace('<path ', '<path fill-rule="evenodd" ')
    body+=path('M0 0H330V32L303 48Q250 16 163 16Q64 18 27 48L0 34Z','#d88162')
    body+=line('M28 334V59Q73 28 163 27Q251 28 302 57V334',INK,3)
    for row in range(7):
        body+=line(f'M0 {72+row*37}h22 M307 {84+row*37}h23','#d79875',2)
    body+=path('M0 341L27 329H304L330 341V356H0Z','#e8b083')+rect(0,356,330,34,'#784b41')
    if i==0:
        body+=line('M17 76Q155 103 311 72',INK,3)
        body+=path('M173 87L249 80L253 162Q236 159 227 168Q202 160 181 171Z','#e9deba')+line('M184 96L189 153 M236 93L240 153','#baaa89')
        body+=group(rect(-4,-12,7,26,'#ad6c36')+line('M0 -7v17',INK,1.2),'translate(100 88) rotate(-14)')
    elif i==1:
        body+=line('M20 119Q147 151 307 116 M22 171Q177 193 306 164',INK,2)
        for x,y,col in [(44,129,'#e8ceab'),(194,130,'#a66157'),(233,127,'#e6d7b0')]:
            body+=path(f'M{x} {y}l34 2l8 65l-20 -4l-18 5Z',col)
            body+=line(f'M{x+4} {y-3}v9 M{x+29} {y-3}v9',INK,2)
    elif i==2:
        for j in range(9):body+=leaf(234+j%3*4,275,(j-4)*17,.9+j%3*.22)
        body+=path('M201 269H274L261 321H218Z','#ad6040')+rect(197,266,80,10,'#d8885b')
        body+=line('M207 278H266 M219 313H259',INK,1.5)
    elif i==3:
        body+=bird(218,132,1.5,-14)+bird(97,93,.58,18)+bird(247,217,.68,25)
        body+=line('M45 261Q136 236 297 241',INK,2)
    elif i==4:
        body+=path('M30 272L90 214H252L301 272Z','#d58062')
        for x in [58,128,198]:body+=path(f'M{x} 272l25 -58h20l-13 58Z','#f3dbaf')
        body+=line('M32 273H300 M49 276V328 M283 276V328',INK,4)
    else:
        body+=path('M48 275Q89 186 141 273','none','#816246',9)+path('M40 271L151 266L141 317Q103 330 55 319Z','#bb8655')
        for j in range(5):body+=line(f'M{48+j*19} 277l12 38 M{51+j*18} 314l13 -37','#5b5141',2)
        body+=line('M45 278L149 272 M52 298L145 292',INK,2)
    if not h:
        x,y,s,r=[(106,155,1.38,-27),(106,202,1.14,39),(110,222,1.14,89),(113,241,1.15,-138),(108,237,1.05,108),(93,275,.92,44)][i]
        body+=glove(x,y,s,r)
        if i<5:body+=line(f'M{x+4} {y-65}q14 -9 18 -20 M{x+14} {y-61}q15 -8 21 -18','#f6e6bd',2)
    else:
        xy=[(101,165,-17),(99,185,10),(103,218,-14),(100,231,-8),(104,237,-22),(89,241,-20)][i]
        body+=hand(*xy)
        if i==1:body+=line('M117 188q59 -36 72 5t-31 15q-16 -11 18 -40',RED,3)
        if i==2:body+=line('M114 217L188 160',INK,4)+path('M166 149q22 -43 58 1q-22 36 -46 37Z','#afc1ae',INK,2)+line('M172 151l25 23 M182 140l26 25 M191 135l24 21 M176 167l27 -29 M185 176l27 -28','#57776b',1)
        if i==3:body+=path('M109 218L181 185L150 231L137 215Z','#f9e6ba',INK,1.4)+line('M137 215l44 -30',INK,1)
        if i==4:body+=line('M115 229L210 142q14 -10 15 0q0 10 -9 8',INK,4)+path('M219 149q-9 -27 18 -37q1 24 -18 37Z',CREAM)
        if i==5:body+=glove(211,221,.98,59)+glove(136,237,.81,-70)
    fid=f"{i+1}{'A' if ((i%2==0)!=h) else 'B'}"
    body+=f'<text x="44" y="377" fill="#fff0d4" font-family="sans-serif" font-size="10" letter-spacing="1.4">WINDOW {fid}</text>'
    body+=f'<text x="291" y="377" text-anchor="end" fill="#fff0d4" font-family="sans-serif" font-size="10">{"S" if fid.endswith("B") else "N"} ↑</text>'
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 330 390" width="330" height="390">'+body+'</svg>'
def make():
    import json
    data={}
    for i in range(6):
        for h in (False,True):
            f='A' if ((i%2==0)!=h) else 'B'
            key=f'{i+1}{f}'
            (BASE/'art'/f'{key}.svg').write_text(scene(i,h))
            data[key]={'title':(HANDS if h else NAMES)[i],'story':(STORIES if h else GLOVES)[i],'sheet':i//2+1}
    (BASE/'art'/'captions.js').write_text('const captions = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n')
if __name__=='__main__':make()
