"""Print plate with three time/pitch ribbons and three spatial odometers."""
from html import escape
import math

INK, PAPER = '#302d28', '#f4efdf'
COLORS = ('#a74828','#375c68','#647241')


def plate(ledger):
    n, rate = ledger['size'], ledger['rate']
    elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="868" viewBox="0 0 1140 868">',
                '<title>沙落成章 · 三幕聆听谱</title>',
                '<desc>三行按幕排列的音高时间图与空间倾倒热图。空心环标出边界散失。</desc>',
                f'<rect width="1140" height="868" fill="{PAPER}"/>']
    def add(tag, **attrs):
        params = ' '.join(f'{k.replace("_","-")}="{v}"' for k,v in attrs.items())
        elements.append(f'<{tag} {params}/>')
    def label(x, y, words, size, color=INK, family='sans-serif', anchor='start'):
        elements.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
                        f'font-family="{family}" font-size="{size}" fill="{color}">{escape(str(words))}</text>')
    def line(x1,y1,x2,y2,c,w=1):
        add('line', x1=x1,y1=y1,x2=x2,y2=y2,stroke=c,stroke_width=w)
    label(49, 48,'FIELD RECORD  /  OPEN BOUNDARY',14)
    label(1090,48,f'{n} × {n}   •   SEED {ledger["seed"]}',14,anchor='end')
    line(49,63,1090,63,INK,2)
    label(49,128,ledger['title'],56,family='serif')
    label(49,162,'倾倒波次的室内乐',19)
    label(1090,115,'每点一个波次 · 空心为散失',20,anchor='end')
    label(1090,151,'横向为幕内时间，纵向为主音高，点径随倾倒格数增加',16,anchor='end')
    for a, act in enumerate(ledger['acts']):
        y = 195 + a*199
        color = COLORS[a]
        ds = [d for d in ledger['drops'] if d['id'].split('.')[0]==act['id']]
        waves = [w for d in ds for w in d['waves']]
        line(49,y,1090,y,INK)
        label(50,y+37,act['id'],27,color,'serif')
        label(50,y+86,act['title'],38,color,'serif')
        label(50,y+124,act['voice'].upper(),14,color)
        label(50,y+150,f"{act['start']/rate:.2f} s",16)
        left, right = 212, 903
        top, bottom = y+32,y+149
        def tx(at):
            return left + (right-left)*(at-act['start'])/(act['end']-act['start'])
        def py(midi):
            return bottom - (midi-36)/54*(bottom-top)
        for m in (48,60,72,84):
            line(left,py(m),right,py(m),'#d2c9b7')
            label(left-8,py(m)+4,str(m),11,anchor='end')
        # Extended scores can exceed the standard range. The edition's plotted
        # range is printed; clamp custom transpositions to the plotted band.
        for drop in ds:
            line(tx(drop['at']),bottom+1,tx(drop['at']),bottom+8,INK)
            for w in drop['waves']:
                cx, cy = tx(w['at']), max(top,min(bottom,py(w['voices'][0]['midi'])))
                r = 2.1+math.sqrt(len(w['sites']))*.73
                add('circle', cx=f'{cx:.2f}',cy=f'{cy:.2f}',r=f'{r:.2f}',
                    fill=PAPER if w['lost'] else color, stroke=color,stroke_width=1.25)
        label(left,y+180,f"{len(ds)} 次投粒     {len(waves)} 波     {sum(w['lost'] for w in waves)} 粒离场",15)
        counts = [0]*(n*n)
        for w in waves:
            for i in w['sites']:
                counts[i] += 1
        step = 113/n
        for i,hits in enumerate(counts):
            add('rect',x=f'{952+i%n*step:.2f}',y=f'{y+24+i//n*step:.2f}',
                width=f'{step-1:.2f}',height=f'{step-1:.2f}',fill=color,
                opacity=f'{.08+.92*hits/max(1,max(counts)):.3f}')
        label(1008,y+159,f'最深 {max(counts)} 次',14,anchor='middle')
    line(49,792,1090,792,INK,2)
    label(49,828,'短线 · 投粒时刻       方阵 · 各格累计倾倒（各幕独立色阶）',16)
    label(1090,828,'AVALANCHE SCORE   /   01',14,anchor='end')
    return '\n'.join(elements+['</svg>'])+'\n'
