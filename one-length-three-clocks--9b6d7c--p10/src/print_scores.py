"""Engrave printable proportional time grids from the same hand-written parts."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from score import ROOT, TITLES, SLUGS, PHRASE, read_score, bpm, start_frame, RATE

pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
PAPER, INK, RED, LINE, PALE = [HexColor(x) for x in ['#fffbf1','#242c29','#94442f','#8e9287','#dddacf']]
W,H = 672,842
LEFT, RIGHT = 114,636
ZH = 'STSong-Light'

def text(c, x,y,s,size=10,font=ZH,color=INK):
    c.setFillColor(color)
    c.setFont(font,size)
    c.drawString(x,y,s)

def line(c, x,y,x2,y2, color,width):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x,y,x2,y2)

def mark(c, x,y,glyph):
    c.setFillColor(INK)
    c.setStrokeColor(INK)
    if glyph=='!':
        c.rect(x-3.2,y-3.2,6.4,6.4,stroke=0,fill=1)
    elif glyph=='+':
        p=c.beginPath()
        p.moveTo(x,y+3.8)
        p.lineTo(x+4.0,y)
        p.lineTo(x,y-3.8)
        p.lineTo(x-4.0,y)
        p.close()
        c.drawPath(p,fill=1,stroke=0)
    elif glyph=='.':
        c.setFillColor(PAPER)
        c.setLineWidth(.9)
        c.circle(x,y,2.3,stroke=1,fill=1)
    else:
        c.circle(x,y,2.35,stroke=0,fill=1)

def header(c, label, number, total, solo):
    c.setFillColor(PAPER)
    c.rect(0,0,W,H,stroke=0,fill=1)
    text(c,36,808,'WORKROOM PIECES     /     PERCUSSION TRIO',8,'Helvetica-Bold',RED)
    text(c,545,808,f'FOLIO   {number:02d}   /   {total:02d}',8,'Helvetica',RED)
    text(c,35,764,'一把尺，三种步速',33)
    text(c,36,739,'One Length, Three Clocks',17,'Times-Italic')
    text(c,480,765,label,21)
    text(c,482,742,'4/4   ·   80 / 120 / 80',11,'Helvetica')
    line(c,36,724,636,724,INK,1)
    for i in range(81):
        x=36+i*7.5
        line(c,x,724,x,724-(6 if i%8==0 else 3 if i%2==0 else 1.5),LINE,.4)
    text(c,36,694,'横读一小节，每拍六格。四根长线是四拍的起点。空处休止，符号落在线上即击。',11)
    for i,(glyph,name) in enumerate([('', '常击'),('+','重击'),('.','轻触'),('!','合桌')]):
        x=42+i*60
        mark(c,x,673,glyph)
        text(c,x+8,670,name,9)
    text(c,339,670,'左栏为小节／速度；每小节的时间见右上。',9,color=RED)
    if solo is not None:
        instruction=['剪刃轻闭、重击合紧；响后放松，勿以余音补拍。','木条弹桌面；重击让木头响，轻触只听关节。','脚跟点木面；方块改用手掌合桌，任其回响。'][solo]
        text(c,36,649,instruction,10)

def stamp(c,bar,y):
    sec=start_frame(bar)//RATE
    text(c,36,y-2,f'{bar:02d}',15,'Times-Bold')
    text(c,60,y-1,f'/{bpm(bar)}',8,'Helvetica')
    text(c,600,y+9,f'{sec//60}:{sec%60:02d}',7,'Helvetica',RED)

def grid(c,events,lanes,top,gap):
    bottom=top-gap*(len(lanes)-1)
    for t in range(25):
        x = LEFT+(RIGHT-LEFT)*t/24
        length = 5 if t%6==0 else 2
        line(c,x,top+length,x,bottom-length,LINE if t%6==0 else PALE, .85 if t%6==0 else .3)
    for j,lane in enumerate(lanes):
        y=top-j*gap
        line(c,LEFT,y,RIGHT,y,LINE,.40)
        if len(lanes)>1:
            text(c,83,y-2.5,TITLES[lane],7)
        for hit in events:
            if hit.lane==lane:
                x=LEFT+(RIGHT-LEFT)*hit.tick/24
                mark(c,x,y,hit.mark)

def part_cue(bars, bar, lane):
    """Mark full-bar rests and exact re-entries even when the other parts are absent."""
    hits = [h for h in bars[bar-1] if h.lane == lane]
    if not hits:
        return '整小节休止，默数四拍'
    if bar > 1 and not any(h.lane == lane for h in bars[bar-2]):
        hit = hits[0]
        beat, tick = divmod(hit.tick, 6)
        when = [f'第{beat+1}拍', f'第{beat+1}拍后六分之一拍', f'第{beat+1}拍后三分之一拍',
                f'第{beat+1}拍后半拍', f'第{beat+1}拍后三分之二拍', f'第{beat+1}拍后六分之五拍'][tick]
        time = hit.frame / RATE
        return f'{when}入，{int(time)//60}:{time%60:06.3f}，本节{len(hits)}击'
    if lane == 0 and 11 <= bar <= 13:
        return f'本节{len(hits)}击。' + PHRASE.get(bar, '数完余下的空格')
    return PHRASE.get(bar, '')


def print_book(solo=None):
    path=ROOT/'scores'/('00-full.pdf' if solo is None else f'0{solo+1}-{SLUGS[solo]}.pdf')
    c=canvas.Canvas(str(path),pagesize=(W,H),invariant=1)
    label='三人总谱' if solo is None else TITLES[solo]+'分谱'
    c.setTitle('一把尺，三种步速 · '+label)
    c.setAuthor('Workroom Pieces')
    bars=read_score()
    num=12 if solo is None else 16
    count=len(bars)//num
    for page in range(count):
        header(c,label,page+1,count,solo)
        for row in range(num):
            bar=page*num+row+1
            if solo is None:
                y=640-47*row
                stamp(c,bar,y-8)
                grid(c,bars[bar-1],range(3),y-4,8)
                if bar in PHRASE:
                    text(c,114,y+3,PHRASE[bar],7.4,color=RED)
            else:
                y=620-33.6*row
                stamp(c,bar,y)
                grid(c,bars[bar-1],[solo],y,0)
                cue = part_cue(bars,bar,solo)
                if cue:
                    text(c,114,y+8,cue,8.1,color=RED)
        line(c,36,89,636,89,INK,.8)
        text(c,36,70,'借拍　13–14 小节：两旧拍等分三击。第 15 小节，每一击成为一新拍（500 毫秒）。',9.8)
        text(c,36,54,'还拍　36–38 小节：三快拍等分两击。第 39 小节，每一击成为一慢拍（750 毫秒）。',9.8)
        text(c,36,28,'4/4    ·    STUDIO SCORE',7,'Helvetica',RED)
        text(c,508,28,f'BARS    {page*num+1:02d} — {(page+1)*num:02d}',8,'Helvetica',RED)
        c.showPage()
    c.save()

if __name__=='__main__':
    (ROOT/'scores').mkdir(exist_ok=True)
    for lane in (None,0,1,2):
        print_book(lane)
