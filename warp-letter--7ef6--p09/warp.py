#!/usr/bin/env python3
"""Warp Letter — a four-shaft namedraft print workshop."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
from xml.etree import ElementTree as ET
from worksheet import sheet
from core import crossings, floats, repair

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
DEFAULT = dict(groups=['AEIMQUY','BFJNRVZ','CGKOSW','DHLPTX'],
               tieup=[[1,2],[2,3],[3,4],[4,1]], treadling=[1,2,3,4,3,2],
               warp='#173e45', weft='#e8ae73', repeats=4)


def require(valid, msg):
    if not valid:
        raise ValueError(msg)


def build(s):
    require(isinstance(s,dict) and set(s)==set(DEFAULT)|{'phrase'}, 'Recipe fields must be phrase, groups, tieup, treadling, warp, weft, repeats.')
    phrase=s['phrase']
    require(isinstance(phrase,str) and 1<=len(phrase)<=64 and phrase.isprintable(), 'Phrase must be 1–64 printable characters.')
    groups=s['groups']
    require(isinstance(groups,list) and len(groups)==4 and all(isinstance(g,str) and 0<len(g)<=128 for g in groups),'Supply four nonempty letter groups.')
    lookup={}
    for shaft, group in enumerate(groups,1):
        for char in unicodedata.normalize('NFC',group):
            char=char.casefold()
            require(char not in lookup and (char.isalnum() or char.isalpha()), 'Group symbols must be distinct alphanumerics after case folding.')
            lookup[char]=shaft
    raw=[]
    letters=[]
    for char in unicodedata.normalize('NFC',phrase):
        if char.isspace() or unicodedata.category(char).startswith('P'):
            continue
        require(char.casefold() in lookup, f'Unmapped character {char!r}. Edit groups in the recipe.')
        letters.append(char)
        raw.append(lookup[char.casefold()])
    require(raw,'Phrase has no mapped letters.')
    valid=lambda x: type(x) is int and 1<=x<=4
    tie=s['tieup']
    require(isinstance(tie,list) and len(tie)==4 and all(isinstance(row,list) and all(valid(x) for x in row) and len(set(row))==len(row) for row in tie),'Tie-up must list four sets of distinct shafts (1–4).')
    picks=s['treadling']
    require(isinstance(picks,list) and 1<=len(picks)<=64 and all(valid(i) for i in picks),'Treadling must list 1–64 treadle numbers (1–4).')
    require(type(s['repeats']) is int and 1<=s['repeats']<=12,'Repeat count must be 1–12.')
    for color in [s['warp'],s['weft']]:
        require(isinstance(color,str) and re.fullmatch('#[0-9a-fA-F]{6}',color),'Use #RRGGBB yarn colors.')
    threading,edits=repair(raw)
    grid=crossings(threading,picks,tie)
    return dict(letters=letters,encoded=raw,threading=threading,repairs=edits,
                drawdown=grid,floats=floats(grid))


def element(parent, tag, **attrs):
    return ET.SubElement(parent,f'{{{NS}}}{tag}',{k:str(v) for k,v in attrs.items()})


def plate(s,d):
    svg=ET.Element(f'{{{NS}}}svg',dict(width='800',height='830',viewBox='0 0 800 830',role='img'))
    element(svg,'title').text='Warp Letter / '+s['phrase']
    element(svg,'desc').text='Front-face drawdown. First end at left, first pick at bottom. Printable structural study.'
    element(svg,'metadata',id='recipe').text=json.dumps(s,ensure_ascii=False)
    def rect(parent,x,y,w,h,color,**attrs):
        return element(parent,'rect',x=x,y=y,width=w,height=h,fill=color,**attrs)
    def label(x,y,value,size=15,**attrs):
        element(svg,'text',x=x,y=y,fill='#233d36',**{'font-size':size,'font-family':'DejaVu Sans, sans-serif',**attrs}).text=value
    rect(svg,0,0,800,830,'#faf6eb')
    label(40,48,'W A R P   L E T T E R',17)
    label(760,48,'FOUR-SHAFT  /  STUDY',13,**{'text-anchor':'end'})
    rect(svg,40,62,720,2,'#233d36')
    # Reserve three baselines. Budget wide capitals and compatibility
    # ligatures conservatively, including when a CJK fallback font is used.
    lines = ['']
    units = 0
    for ch in s['phrase']:
        cost = max(1, len(unicodedata.normalize('NFKD', ch)))
        if units + cost > 25 and lines[-1]:
            lines.append('')
            units = 0
        lines[-1] += ch
        units += cost
    font = min(46 if len(s['phrase']) <= 12 else 23, 70 / len(lines))
    for i, line in enumerate(lines):
        y = 110 + (i - (len(lines) - 1) / 2) * font
        label(40,y,line,font,id=f'name-line-{i}',**{'font-family':'DejaVu Serif, serif','xml:space':'preserve'})
    grid=d['drawdown']
    rows,cols=len(grid),len(grid[0])
    count=s['repeats']
    # Fit square crossings. Fill height with complete vertical repeats.
    cell=min(720/(cols*count),460/rows)
    w=cell*cols*count
    vertical=max(1,int(460/(rows*cell)+1e-9))
    h=cell*rows*vertical
    ox,oy=(800-w)/2,150+(460-h)/2
    defs=element(svg,'defs')
    pat=element(defs,'pattern',id='repeat',width=cols,height=rows,patternUnits='userSpaceOnUse')
    for r,row in enumerate(grid):
        for c,up in enumerate(row):
            rect(pat,c,rows-r-1,1,1,s['warp'] if up else s['weft'])
    region=element(svg,'g',transform=f'translate({ox} {oy}) scale({cell})',**{'shape-rendering':'crispEdges'})
    rect(region,0,0,cols*count,rows*vertical,'url(#repeat)')
    rect(svg,40,630,720,1,'#233d36')
    label(40,658,f'{cols} ends × {rows} picks per repeat     /     {count} across × {vertical} high',17)
    for j,(axis,color) in enumerate([('Warp',s['warp']),('Weft',s['weft'])]):
        rect(svg,40+155*j,683,18,18,color)
        label(68+155*j,698,axis)
    label(40,739,f'{len(d["repairs"])} parity bridges   ·   First end at left, first pick at bottom.')
    unbound=sum(f['length'] is None for f in d['floats'])
    longest=max((f['length'] or 0 for f in d['floats']),default=0)
    label(40,772,f'Longest finite float: {longest or "none"}   /   Unbounded lines: {unbound}',17)
    label(40,806,'Front face  ·  structural simulation',12)
    return ET.tostring(svg,encoding='utf-8',xml_declaration=True)


def instructions(s,d):
    def seq(a):return ' '.join(map(str,a))
    lines=[s['phrase'],'Four-shaft rising shed. Thread left to right; first pick at bottom.',
           'Letter order: '+seq(d['letters']),'Encoded shafts: '+seq(d['encoded']),
           f'Thread this unit {s["repeats"]} times: '+seq(d['threading'])]
    lines.extend(f'Treadle {i}: lift '+(seq(v) or 'no shafts') for i,v in enumerate(s['tieup'],1))
    lines+=['Cycle treadles: '+seq(s['treadling']), 'Parity bridges (1-based):']
    for e in d['repairs']:
        i=e['after_letter']
        lines.append(f'End {e["end"]}: insert shaft {e["shaft"]} after letter {i}; neighbors {d["encoded"][i-1]} and {d["encoded"][i%len(d["encoded"])]} have equal parity.'+(' Repeat seam.' if e['seam'] else ''))
    if not d['repairs']:lines.append('No bridges required.')
    lines+=['Float ledger: see draft.json. Length null = unbounded across repeats.',
            'Warp line = end numbered from left; start = pick from bottom. Weft line = pick from bottom; start = end from left.']
    return '\n'.join(lines)+'\n'


def export(s,folder):
    d=build(s)
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError('Choose a new or empty output directory.')
    folder.mkdir(parents=True,exist_ok=True)
    for name,data in [('recipe.json',s),('draft.json',d)]:
        (folder/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (folder/'plate.svg').write_bytes(plate(s,d))
    (folder/'loom.svg').write_bytes(sheet(s,d))
    (folder/'instructions.txt').write_text(instructions(s,d),encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    for name,helptext in [('name','Draft a phrase using alphabetic groups'),('build','Build an editable JSON recipe'),('reopen','Recover the recipe embedded in a Warp Letter SVG and regenerate the complete bundle')]:
        sp=sub.add_parser(name,help=helptext)
        sp.add_argument('input',metavar='PHRASE' if name=='name' else 'FILE')
        sp.add_argument('out',type=Path,help='New or empty output directory')
    a=p.parse_args()
    if a.cmd=='name':s=dict(DEFAULT,phrase=a.input)
    elif a.cmd=='build':s=json.loads(Path(a.input).read_text(encoding='utf-8'))
    else:
        doc=ET.parse(a.input)
        meta=doc.find(f'{{{NS}}}metadata[@id="recipe"]')
        require(meta is not None and meta.text, 'No Warp Letter recipe in SVG.')
        s=json.loads(meta.text)
    export(s,a.out)
    print(a.out/'plate.svg')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,ET.ParseError) as exc:
        sys.exit('warp: '+str(exc))
