"""Printable disc and time-proportional valve plates. Only local SVG primitives."""
from html import escape
import math

from rotor import TICKS, centres

PAPER = '#f7f3e8'
INK = '#272829'
FAINT = '#d8d3c6'
MUTED = '#655f54'
PALETTE = ('#38486b', '#ae492f', '#516a50', '#3e6780', '#816029', '#784a64', '#526a69', '#544c82')
FONT = "system-ui, 'Noto Sans CJK SC', sans-serif"
SERIF = "Georgia, 'Noto Serif CJK SC', serif"


def label(x, y, words, size=15, color=INK, **attrs):
    args = ' '.join(f'{k.replace("_","-")}="{escape(str(v), quote=True)}"' for k, v in attrs.items())
    return f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" {args}>{escape(str(words))}</text>'


def line(x, y, xx, yy, color=FAINT, width=1):
    return f'<path d="M{x:.2f},{y:.2f} L{xx:.2f},{yy:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def rect(x, y, w, h, color):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{color}"/>'


def circle(x, y, r, fill, stroke='none'):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}"/>'


def page(height, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 {height}" font-family="{FONT}">',
            f'<title>{escape(title)}</title>', rect(0, 0, 1100, height, PAPER)]


def point(r, tick):
    a = tick / TICKS * 2 * math.pi
    return 325 + r * math.sin(a), 386 - r * math.cos(a)


def opening(radius, tick, width):
    inner, outer = radius - 6.7, radius + 6.7
    a, b = tick - width / 2, tick + width / 2
    pairs = [point(outer, a), point(outer, b), point(inner, b), point(inner, a)]
    p, q, r, s = (f'{x:.3f},{y:.3f}' for x, y in pairs)
    return f'<path d="M{p} A{outer},{outer} 0 0 1 {q} L{r} A{inner},{inner} 0 0 0 {s} Z" fill="{PAPER}"/>'


def disc(score):
    rings = score['rings']
    p = page(708, score['title'] + ' • 孔盘图')
    p += [label(45, 45, 'SEEBECK  /  DISC STUDIES', 14, letter_spacing=2.5),
          label(1053, 45, 'PLATE   01', 14, text_anchor='end'), line(45, 61, 1055, 61, INK),
          label(45, 109, '同心孔盘', 36, font_family=SERIF),
          label(1055, 105, '0.5° / 格　 ·　 720 格 / 转', 16, text_anchor='end')]
    p += [circle(325, 386, 241, INK)]
    for t in range(0, TICKS, 5):
        radius = 255 if t % 60 == 0 else (251 if t % 15 == 0 else 246)
        p.append(line(*point(243, t), *point(radius,t), INK))
    for tick, mark in [(0,'0°'),(180,'90°'),(360,'180°'),(540,'270°')]:
        x,y = point(274,tick)
        if tick == 0:
            y = 123
        elif tick == 360:
            y = 647
        p.append(label(x,y+4,mark,12,text_anchor='middle'))
    for i, ring in enumerate(rings):
        rad = 72 + i * (154 / max(1, len(rings)-1))
        for hole in centres(ring):
            p.append(opening(rad, hole, ring['width']))
        y = 199 + 49 * i
        p += [circle(641, y-6, 6, PALETTE[i]), label(661,y,ring['name'],19),
              label(782,y,ring['id'],15,MUTED), label(907,y,str(len(centres(ring))),16,text_anchor='middle'),
              label(1024,y,f"{ring['width']:g}",16,text_anchor='end'), line(631,y+14,1044,y+14)]
    p += [circle(325,386,22,PAPER), circle(325,386,4,INK), label(630,154,'孔轨 / 由内向外',15,MUTED),
          label(907,154,'孔数',15,MUTED,text_anchor='middle'), label(1024,154,'宽 / 格',15,MUTED,text_anchor='end'),
          line(630,164,1044,164,INK), label(630,609,'顶端为零，格数沿顺时针增加。',16),
          label(630,637,'白色扇缝的角宽对应谱面孔宽。',16),line(45,663,1055,663,INK),
          label(45,691,score['title'],13),label(1055,691,'ROTATION   /   MASK',12,text_anchor='end',letter_spacing=1.5),'</svg>']
    return '\n'.join(p)


def valves(score):
    rings = score['rings']
    movements = score['movements']
    panel = 189 + 25 * len(rings)
    h = 192 + panel * len(movements)
    p = page(h, score['title'] + ' • 吹奏谱')
    p += [label(45,43,'SEEBECK  /  PERFORMANCE SCORE',14,letter_spacing=2.1),label(1055,43,'PLATE   02',14,text_anchor='end'),
          line(45,60,1055,60,INK),label(45,108,'吹奏谱',36,font_family=SERIF),
          label(1055,104,'线：转 / 秒　　色块：吹气时段　　块高：气压',16,text_anchor='end')]
    left, right = 165, 1048
    elapsed = 0
    for i, m in enumerate(movements):
        y = 131 + i * panel
        beat_x = lambda beat: left + beat * (right-left) / m['beats']
        def speed_y(speed):
            speeds = [value for _,value in m['motor']]
            scale = max(speeds)-min(speeds)
            return y+106 - 24*(speed-min(speeds))/scale if scale else y+94
        p += [line(45,y,1055,y,INK),label(46,y+34,f'{i+1:02}　{m["title"]}',25,font_family=SERIF),
              label(1050,y+32,f'{elapsed:.2f} s　 /　 ♩ = {m["bpm"]}',17,text_anchor='end'),
              label(45,y+61,m['instruction'],15,MUTED),label(46,y+99,'转速',15)]
        for (b,v),(b2,v2) in zip(m['motor'],m['motor'][1:]):
            p.append(line(beat_x(b),speed_y(v),beat_x(b2),speed_y(v2),INK,1.7))
        for b,v in m['motor']:
            x, yy = beat_x(b),speed_y(v)
            p.extend([circle(x,yy,2.3,INK),label(x,yy-6,f'{v:g}',11,MUTED,text_anchor='middle')])
        step = max(1,math.ceil(m['beats']/18))
        for b in range(0,math.ceil(m['beats']),step):
            x=beat_x(b)
            p.append(line(x,y+117,x,y+119+25*len(rings),FAINT))
            if b % (2*step) == 0:
                p.append(label(x,y+143+25*len(rings),b,11,MUTED,text_anchor='middle'))
        for ri, ring in enumerate(rings):
            row = y + 131 + ri * 25
            p.extend([label(47,row+4,ring['name'],14),line(left,row,right,row)])
            for start,length,rid,pressure,_ in m['gates']:
                if rid == ring['id']:
                    thick = 4 + 11*pressure
                    p.append(rect(beat_x(start),row-thick/2,length/m['beats']*(right-left),thick,PALETTE[ri]))
        p.append(label(45,y+143+25*len(rings),'拍 / 从 0 数',12,MUTED))
        elapsed += m['beats'] * 60 / m['bpm']
    p.extend([line(45,h-47,1055,h-47,INK),label(45,h-21,score['title'],13),
              label(1055,h-21,f'总长 {elapsed:.2f} s　 /　 {len(rings)} 轨',13,text_anchor='end'),'</svg>'])
    return '\n'.join(p)
