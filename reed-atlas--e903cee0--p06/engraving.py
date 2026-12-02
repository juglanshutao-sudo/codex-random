"""Emit a printable A4 score with a shared time scale within each system."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import ceil
from xml.etree import ElementTree as ET
from notation import ScoreError

INK, GREEN, PALE, LINE = "#172e29", "#296756", "#eaf2ea", "#c2cfc6"
WIDTH, HEIGHT = 794, 1123
LEFT, RIGHT, SYSTEMS = 58, 736, 4
MAX_CELLS = 24


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_","-"):str(v) for k,v in attrs.items()})


def text(parent,x,y,s,size=13,color=INK,**attrs):
    el = node(parent,"text",x=x,y=y,font_size=size,fill=color,**attrs)
    el.text = str(s)
    return el


def line(parent,x1,y1,x2,y2,color=LINE,width=1,**attrs):
    return node(parent,"line",x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=width,**attrs)


@dataclass
class Chunk:
    number: int
    offset: F
    notes: list

    @property
    def duration(self):
        return sum(n.duration for n in self.notes)


def fits(notes):
    return sum(n.duration for n in notes) <= MAX_CELLS*min(n.duration for n in notes)


def systems(score):
    """Prefer a barline break, split inside a dense bar if needed, keep true time spacing."""
    chunks = []
    for i,bar in enumerate(score.bars,score.first_bar):
        pending, offset = [], F(0)
        for note in bar:
            if pending and not fits(pending+[note]):
                chunk = Chunk(i,offset,pending)
                chunks.append(chunk)
                offset += chunk.duration
                pending = []
            pending.append(note)
        chunks.append(Chunk(i,offset,pending))
    rows, row = [], []
    for chunk in chunks:
        trial = [n for c in row+[chunk] for n in c.notes]
        if row and (len(row)>=2 or not fits(trial)):
            rows.append(row)
            row = []
        row.append(chunk)
    return rows+[row]


def draw_note(parent,x,y,n,w):
    g = node(parent,"g",data_x=f"{x:.3f}",data_duration=str(n.duration),data_fingers=n.fingers)
    desc = "rest" if n.pitch is None else f"{n.label}, written MIDI {n.pitch}, sounding MIDI {n.pitch+12}, holes {n.fingers}"
    node(g,"title").text = f"{desc}, duration {n.duration} whole notes"
    text(g,x,y+21,n.label if n.pitch is not None else "rest",15,
         font_weight="bold",text_anchor="middle")
    if n.pitch is None:
        line(g,x-5,y+69,x+5,y+69,GREEN,2)
    else:
        if n.pitch >= 74:
            text(g,x+9,y+40,"+",12,GREEN,font_weight="bold")
        for hole,state in enumerate(n.fingers):
            cy = y+40+hole*11.5+(5 if hole>2 else 0)
            node(g,"circle",cx=x,cy=cy,r=4.15,stroke=INK,stroke_width=1.3,
                 fill=INK if state=="1" else "white")
            if state=="h":
                node(g,"path",d=f"M {x} {cy-4.15} a 4.15 4.15 0 0 0 0 8.3 Z",fill=INK)
    line(g,x,y+120,x+w-4,y+120,GREEN if n.pitch is not None else LINE,1.5)
    line(g,x,y+117,x,y+123,GREEN,1.3)


def draw_pulse_ruler(svg, chunk, score, offset, x, y, scale):
    unit = F(1,score.meter[1])
    step_width = float(unit)*scale
    # Keep every meter unit timed, but thin labels on very compressed long meters.
    group = node(svg,"g",data_ruler_bar=chunk.number)
    end = offset + chunk.duration
    line(group,x,y,x+float(chunk.duration)*scale,y,LINE)
    split = step_width>=22 and any(n.duration % unit for n in chunk.notes)
    step = unit/2 if split else unit
    cursor = -(-offset//step)*step
    stride = max(1, ceil(24/step_width))
    while cursor < end:
        gx = x+float(cursor-offset)*scale
        count = cursor/unit
        whole = count.denominator==1
        line(group,gx,y-(5 if whole else 1),gx,y+(1 if whole else 4),
             GREEN if whole else INK,1.4 if whole else 1,data_pulse=str(count))
        if whole and int(count)%stride==0:
            text(group,gx,y+17,str(int(count)+1),12,GREEN,text_anchor="middle")
        cursor += step


def draw_row(svg,y,chunks,score):
    total = sum(c.duration for c in chunks)
    scale = (RIGHT-LEFT-16)/float(total)
    x = LEFT+8
    for chunk in chunks:
        start = x
        label = f"BAR {chunk.number:02d}" + ("  /  CONT." if chunk.offset else "")
        text(svg,x,y,label,10,GREEN,font_weight="bold",letter_spacing="1.2")
        line(svg,x-9,y+9,x-9,y+129)
        beat = F(3 if score.meter[1]==8 and score.meter[0]%3==0 and score.meter[0]>3 else 1, score.meter[1])
        offset = chunk.offset + (score.pickup_shift if chunk.number==1 else 0)
        first_beat = (offset//beat+1)*beat
        while first_beat < offset+chunk.duration:
            gx = start + float(first_beat-offset)*scale
            line(svg,gx,y+29,gx,y+114,LINE,0.8,stroke_dasharray="2 5")
            first_beat += beat
        draw_pulse_ruler(svg,chunk,score,offset,start,y+145,scale)
        for n in chunk.notes:
            w = float(n.duration)*scale
            draw_note(svg,x,y+6,n,w)
            x += w
    line(svg,x-1,y+9,x-1,y+129)


def svg_pages(score):
    rows = systems(score)
    pages = [rows[i:i+SYSTEMS] for i in range(0,len(rows),SYSTEMS)]
    for page,lines in enumerate(pages,1):
        root = ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"210mm",
            "height":"297mm","viewBox":f"0 0 {WIDTH} {HEIGHT}","role":"img",
            "font-family":"DejaVu Sans, sans-serif","aria-labelledby":"sheet-title"})
        node(root,"title",id="sheet-title").text = f"{score.title} · D whistle fingerings, page {page}"
        node(root,"rect",width=WIDTH,height=HEIGHT,fill="white")
        line(root,LEFT,51,RIGHT,51,INK,2)
        text(root,LEFT,76,"REED ATLAS",13,GREEN,font_weight="bold",letter_spacing="2.2")
        text(root,RIGHT,76,f"D WHISTLE    /    {page:02d} · {len(pages):02d}",12,GREEN,text_anchor="end")
        size = min(52,max(12,1000/max(1,len(score.title))))
        text(root,LEFT,149,score.title,size,font_family="DejaVu Serif, serif")
        a,b=score.meter
        text(root,LEFT,192,f"{score.key}     ·     {a}/{b} time     ·     {score.pulse} note = {score.bpm} bpm",16)
        if score.practice:
            last_bar = score.first_bar+len(score.bars)-1
            text(root,RIGHT,192,f"Bars {score.first_bar}–{last_bar}  ·  {score.passes} pass{'es' if score.passes!=1 else ''}",
                 15,GREEN,text_anchor="end")
        line(root,LEFT,217,RIGHT,217,INK)
        for i,chunks in enumerate(lines):
            draw_row(root,252+179*i,chunks,score)
        node(root,"rect",x=LEFT-4,y=964,width=RIGHT-LEFT+8,height=84,rx=3,fill=PALE)
        text(root,LEFT+12,990,"READING THE TAB",11,GREEN,font_weight="bold",letter_spacing="1.3")
        text(root,LEFT+12,1013,"Top hole nearest mouthpiece.  Filled = closed   ·   Open = lifted   ·   Half = half-covered",13)
        text(root,LEFT+12,1034,"+  Upper register     ·     Stroke = hold     ·     Numbers = meter units, short ticks = half units",13)
        line(root,LEFT,1072,RIGHT,1072)
        text(root,LEFT,1093,"High D whistle   /   Sounds one octave above written pitch",11,GREEN)
        text(root,RIGHT,1093,f"{page} / {len(pages)}",11,GREEN,text_anchor="end")
        yield ET.tostring(root,encoding="utf-8",xml_declaration=True)
