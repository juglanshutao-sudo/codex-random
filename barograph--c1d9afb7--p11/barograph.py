"""Barograph — editable rhythm scores to millimetre-accurate cut sheets."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
from html import escape
import math
from pathlib import Path
import re
import tempfile
import unicodedata
from xml.etree.ElementTree import Element, SubElement, tostring

from rehearsal import write_midi, write_wav
from layout import break_lines, place_measure, profile, widths_for_line

PAPERS = {'a4': (210, 297), 'letter': (215.9, 279.4)}
INK = '#192628'
ACCENT = '#734426'
MONO = "DejaVu Sans Mono,monospace"
SANS = "DejaVu Sans,sans-serif"
SERIF = "Liberation Serif,Georgia,serif"


@dataclass(frozen=True)
class Event:
    tick: int
    unit: int
    rest: bool
    dot: bool
    length: int


@dataclass
class Score:
    title: str
    subtitle: str
    voices: list
    meter: str
    total: int
    group: int
    tempo: int | None
    bars: list


def parse_score(source):
    settings, rows = {}, []
    for line_num, raw in enumerate(source.splitlines(),1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if any(not c.isprintable() and c != '\t' for c in line):
            raise ValueError(f"line {line_num}: unsupported control character")
        if ':' in line:
            key, value = (s.strip() for s in line.split(':', 1))
            if rows or key not in ('title','subtitle','voices','meter','tempo') or key in settings:
                raise ValueError(f"line {line_num}: unexpected or duplicate header {key!r}")
            if not value or len(value)>120:
                raise ValueError(f"line {line_num}: {key} needs 1–120 characters")
            settings[key] = value
        else:
            rows.append((line_num, line))
    for key in ('title','voices','meter'):
        if key not in settings:
            raise ValueError(f"missing {key} header")
    voices = [s.strip() for s in settings['voices'].split('|')]
    if not 1<=len(voices)<=3 or any(not 1<=len(v)<=16 for v in voices):
        raise ValueError("voices: supply 1–3 names of 1–16 characters separated by |")
    if not re.fullmatch(r'(?:[1-9]|1[0-6])/(?:2|4|8|16)',settings['meter']):
        raise ValueError("meter: use numerator 1–16 and denominator 2, 4, 8 or 16")
    num, den = map(int,settings['meter'].split('/'))
    total = num * (32//den)
    group = (32//den) * (3 if den==8 and num>3 and num%3==0 else 1)
    tempo = settings.get('tempo')
    if tempo is not None and (not re.fullmatch(r'[0-9]{1,3}',tempo) or not 20<=int(tempo)<=300):
        raise ValueError("tempo: use a quarter-note pulse of 20–300 per minute")
    bars = []
    for index,(line_num,row) in enumerate(rows,1):
        parts = row.split('|')
        context = f"line {line_num}, measure {index}"
        if len(parts)!=len(voices):
            raise ValueError(f"{context}: expected {len(voices)} voices, found {len(parts)}")
        lanes = []
        for voice,part in zip(voices,parts):
            tick, events = 0, []
            for token in part.split():
                match = re.fullmatch(r'(r?)(16|8|4|2|1)(\.?)',token)
                if not match:
                    raise ValueError(f"{context}, {voice}: unknown rhythm {token!r}")
                rest,unit,dot = match.groups()
                unit = int(unit)
                length = 32//unit
                if dot:
                    length += length//2
                events.append(Event(tick,unit,bool(rest),bool(dot),length))
                tick += length
            if tick!=total:
                raise ValueError(f"{context}, {voice}: has {Fraction(tick,32)} whole notes; "
                                 f"expected {settings['meter']}")
            lanes.append(events)
        bars.append(lanes)
    if not bars:
        raise ValueError("score has no measures")
    return Score(settings['title'], settings.get('subtitle',''), voices, settings['meter'],
                 total, group, int(tempo) if tempo else None, bars)


@dataclass
class Pages:
    width: float
    height: float
    margin: float
    profiles: list
    systems: list
    card_height: float
    step: float
    top: float


def card_meter(score):
    return score.meter + (f'  ♩{score.tempo}' if score.tempo else '')


def pages_for(score,paper,margin):
    width,height = PAPERS[paper]
    if not math.isfinite(margin) or not 8<=margin<=35:
        raise ValueError("margin must be 8–35 mm")
    # A physical label gutter is part of each indivisible card's minimum width.
    cells = max(sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 1
                    for c in name) for name in score.voices)
    inset = 5.0 + cells*1.60
    number_digits = max(2,len(str(len(score.bars))))
    card_minimum = 6 + number_digits*1.65 + len(card_meter(score))*1.75
    profs = [profile([[(e.tick,e.dot) for e in lane] for lane in bar],score.total,
                     inset,card_minimum)
             for bar in score.bars]
    systems = break_lines(profs,width-2*margin)
    top = margin+36
    card_height = 19.5+11*(len(score.voices)-1)
    step = card_height+6
    count = 1 + int((height-margin-12-top-card_height)//step)
    chunks = [systems[i:i+count] for i in range(0,len(systems),count)]
    return Pages(width,height,margin,profs,chunks,card_height,step,top)


def fmt(v):
    return f"{v:.3f}".rstrip('0').rstrip('.') if isinstance(v,float) else str(v)


def node(parent,name,**attrs):
    return SubElement(parent,name,{k.replace('_','-'):fmt(v) for k,v in attrs.items()})


def line(parent,x1,y1,x2,y2,weight=.3,color=INK,**attrs):
    return node(parent,'line',x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=weight,**attrs)


def label(parent,x,y,words,size,font=SANS,color=INK,**attrs):
    n = node(parent,'text',x=x,y=y,font_size=size,font_family=font,fill=color,**attrs)
    n.text = str(words)
    return n


def fit(parent,x,y,text,size,room,font=SANS,**attrs):
    # Conservative fallback-font advance estimate. Compress long labels within their slot.
    units = sum(1.05 if unicodedata.east_asian_width(c) in ('W','F') else
                1.0 if c in 'MW@%' else .76 for c in text)
    obj = label(parent,x,y,text,size,font,**attrs)
    if units*size>room:
        obj.set('textLength',fmt(room))
        obj.set('lengthAdjust','spacingAndGlyphs')
    return obj


def beam_sets(events,beat):
    chunks, pending = [], []
    for i,ev in enumerate(events):
        if pending and (events[pending[0]].tick//beat!=ev.tick//beat or ev.rest or ev.unit<8):
            chunks.append(pending)
            pending = []
        if not ev.rest and ev.unit>=8 and ev.tick//beat==(ev.tick+ev.length-1)//beat:
            pending.append(i)
        elif pending:
            chunks.append(pending)
            pending = []
    return [c for c in [*chunks,pending] if len(c)>=2]


def shape(parent,d,**attrs):
    return node(parent,'path',d=d,**attrs)


def rest_shape(parent,unit):
    if unit<=2:
        node(parent,'rect',x=-1.25,y=0 if unit==1 else -1.05,width=2.5,height=1.05)
    elif unit==4:
        shape(parent,'M -.75 -3.35 L 1.05 -1.18 L .14 .05 L 1.06 1.42 Q -.88 .95 -.75 2.12 Q -.68 2.9 .12 3.3 Q -2.3 2.52 -1.72 1.09 Q -1.28 .28 -.22 .56 L -1.18 -.68 L -.04 -1.94 Z')
    else:
        count = 2 if unit==16 else 1
        for n in range(count):
            yy = -2.1+1.8*n
            node(parent,'circle',cx=-.65,cy=yy,r=.63)
            shape(parent,f'M -.65 {yy+.3} Q .3 {yy+.95} 1.1 {yy-.15}',
                  fill='none',stroke=INK,stroke_width=.42)
        line(parent,1.12,-2.4,.05-count*.2,1.4+count*.6,.42)


def draw_lane(bar,events,positions,base,y,beat,lane_number):
    blocks = beam_sets(events,beat)
    joined = {index for seq in blocks for index in seq}
    for i,ev in enumerate(events):
        x = base+positions[ev.tick]
        item = node(bar,'g',**{'class':'event'},data_tick=ev.tick,data_x=x,
                    data_voice=lane_number,transform=f'translate({fmt(x)} {fmt(y)})',fill=INK)
        if ev.rest:
            rest_shape(item,ev.unit)
        else:
            node(item,'ellipse',cx=0,cy=0,rx=1.69 if ev.unit==1 else 1.30,
                 ry=.87,transform='rotate(-18)',fill=INK)
            if ev.unit<=2:
                node(item,'ellipse',cx=0,cy=0,rx=1.0 if ev.unit==1 else .90,
                     ry=.43,transform='rotate(-23)',fill='white')
            if ev.unit!=1:
                line(item,1.11,-.29,1.11,-6.25,.33)
            if ev.unit>=8 and i not in joined:
                for j in range(2 if ev.unit==16 else 1):
                    shape(item,'M 1.09 -6.3 Q 1.34 -5.42 2.34 -4.77 Q 3.55 -3.74 2.66 -2.06 Q 2.88 -3.8 1.08 -4.5 Z',
                          transform=f'translate(0 {j*1.45})')
        if ev.dot:
            node(item,'circle',cx=2.22,cy=-.94,r=.37)
    for seq in blocks:
        stems = [base+positions[events[i].tick]+1.11 for i in seq]
        node(bar,'rect',x=stems[0]-.16,y=y-6.3,width=stems[-1]-stems[0]+.32,height=.80,fill=INK)
        for n,i in enumerate(seq):
            if events[i].unit!=16:
                continue
            if n+1<len(seq) and events[seq[n+1]].unit==16:
                left,right = stems[n],stems[n+1]
            elif n and events[seq[n-1]].unit==16:
                continue
            else:
                adjacent = stems[n+1] if n==0 else stems[n-1]
                length = math.copysign(min(abs(adjacent-stems[n])*.40,2.3),adjacent-stems[n])
                left,right = sorted((stems[n],stems[n]+length))
            node(bar,'rect',x=left-.16,y=y-4.9,width=right-left+.32,height=.68,fill=INK)


def render_page(score, pages, index):
    w,h,m = pages.width,pages.height,pages.margin
    root = Element('svg',{'xmlns':'http://www.w3.org/2000/svg','width':fmt(w)+'mm',
                          'height':fmt(h)+'mm','viewBox':f'0 0 {w} {h}','role':'img'})
    node(root,'title').text = f"{score.title} · {index+1}/{len(pages.systems)}"
    node(root,'desc').text = f"Cuttable rhythm measures for {', '.join(score.voices)}, {score.meter}."
    node(root,'rect',x=0,y=0,width=w,height=h,fill='white')
    available = w-2*m
    label(root,m,m+1,'BAROGRAPH',2.8,MONO,ACCENT,font_weight='bold',letter_spacing=.55)
    label(root,w-m,m+1,f'{index+1:02} / {len(pages.systems):02}',2.8,MONO,text_anchor='end')
    line(root,m,m+4,w-m,m+4,.32)
    fit(root,m,m+15.4,score.title,9.2,available,SERIF,font_weight='bold')
    if score.subtitle:
        fit(root,m,m+21.4,score.subtitle,3.8,available,SERIF,font_style='italic')
    voices = '    /    '.join(f'{i+1}  {v}' for i,v in enumerate(score.voices))
    fit(root,m,m+29,voices,3.2,available-52)
    meta = score.meter + (f'   ·   ♩ = {score.tempo}' if score.tempo else '')
    label(root,w-m,m+29,meta,3.2,SANS,text_anchor='end')
    for row,(first,end) in enumerate(pages.systems[index]):
        top = pages.top+row*pages.step
        bottom = top+pages.card_height
        widths = widths_for_line(pages.profiles[first:end],available,end==len(score.bars))
        x = m
        for bar_num,bw in zip(range(first,end),widths):
            bar = node(root,'g',**{'class':'measure'},data_measure=bar_num+1,
                       data_x=x,data_width=bw,data_top=top,data_height=pages.card_height)
            node(bar,'rect',x=x,y=top,width=bw,height=pages.card_height,fill='none',
                 stroke='#a3a4a0',stroke_width=.18,stroke_dasharray='1.15 1.1')
            label(bar,x+1.6,top+4.2,f'{bar_num+1:02}',2.55,MONO,ACCENT,font_weight='bold')
            label(bar,x+bw-1.6,top+4.2,card_meter(score),2.55,SANS,text_anchor='end')
            positions = place_measure(pages.profiles[bar_num],bw)
            for voice,events in enumerate(score.bars[bar_num]):
                y = top+13.5+11*voice
                line(bar,x+positions[0]-2.0,y,x+bw-1,y,.23,'#586060')
                line(bar,x+bw-1,y-1.65,x+bw-1,y+1.65,.35)
                label(bar,x+1.4,y+.9,score.voices[voice],2.5,MONO,INK,
                      **{'class':'voice-name','id':f'bar-{bar_num+1}-voice-{voice+1}'})
                draw_lane(bar,events,positions,x,y,score.group,voice+1)
            x += bw
    y = h-m-3
    line(root,m,y,m+30,y,.32)
    for dx in (0,10,20,30):
        line(root,m+dx,y-1.25,m+dx,y+.25,.32)
    label(root,m,y+3.8,'30 mm',2.5,MONO)
    label(root,w-m,y+2,'PRINT 100%   /   CUT ON DASHES',2.45,MONO,text_anchor='end')
    return tostring(root,encoding='unicode')


def export_file(score,pages,path,page):
    path = Path(path)
    suffix = path.suffix.lower()
    n = len(pages.systems)
    if suffix == '.svg':
        if page is None and n>1:
            raise ValueError(f"score has {n} pages; select --page 1–{n} or export .html for all")
        if page is not None and not 1<=page<=n:
            raise ValueError(f"page must be 1–{n}")
        content = render_page(score,pages,(page or 1)-1)
    elif suffix == '.html':
        if page is not None:
            raise ValueError("--page selects one sheet for SVG; HTML includes every page")
        css = f'@page{{size:{pages.width}mm {pages.height}mm;margin:0}}'
        css += ('*{box-sizing:border-box}body{margin:0;background:#c7c9c6}'
                'svg{display:block;margin:10mm auto;background:white;break-after:page}'
                'svg:last-child{break-after:auto}@media print{body{background:white}svg{margin:0}}')
        content = (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(score.title)}</title>'
                   f'<style>{css}</style><body>' +
                   ''.join(render_page(score,pages,i) for i in range(n)) + '</body></html>')
    else:
        raise ValueError("choose .svg, .html, .mid or .wav output")
    with atomic_output(path) as stream:
        stream.write(content.encode('utf-8'))


@contextmanager
def atomic_output(path):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('wb',dir=path.parent,delete=False) as f:
            temporary = Path(f.name)
            yield f
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path,help='UTF-8 .rhythm source')
    cli.add_argument('output',type=Path,help='SVG sheet, printable HTML, rehearsal MIDI (.mid) or stereo WAV')
    cli.add_argument('--paper',choices=PAPERS,default='a4')
    cli.add_argument('--margin',type=float,default=16,metavar='MM')
    cli.add_argument('--page',type=int,help='1-based SVG page selection')
    args = cli.parse_args()
    try:
        if args.source.resolve()==args.output.resolve():
            raise ValueError("source and output must be different files")
        score = parse_score(args.source.read_text(encoding='utf-8'))
        suffix = args.output.suffix.lower()
        if suffix in ('.mid','.wav'):
            if args.page is not None:
                raise ValueError("--page applies to printed SVG sheets")
            with atomic_output(args.output) as stream:
                writer = write_midi if suffix=='.mid' else write_wav
                writer(score,stream)
            print(f"{args.output} · 1 count-in + {len(score.bars)} measures · ♩ = {score.tempo or 96}")
            return
        pages = pages_for(score,args.paper,args.margin)
        export_file(score,pages,args.output,args.page)
    except (OSError,ValueError) as exc:
        cli.exit(2,f"barograph: {exc}\n")
    systems = sum(map(len,pages.systems))
    print(f"{args.output} · {len(score.bars)} measures · {systems} systems · {len(pages.systems)} pages")


if __name__=='__main__':
    main()
