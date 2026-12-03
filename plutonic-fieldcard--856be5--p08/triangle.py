"""Render an archival SVG sheet with chart field numbers and sample ledger."""
from fractions import Fraction
from html import escape
from math import sqrt
from fieldcard import BANDS, CUTS

def pos(q,r):
    return (58+640*((1-q/100)*(1-r/100)+q/200), 698-640*sqrt(3)/2*q/100)

def render(cards):
    plotted = [c for c in cards if c.get('fields')]
    height = max(837, 244+len(plotted)*49)
    doc = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 {height}" role="img" aria-labelledby="title desc">',
           '<title id="title">Plutonic fieldcard — QAP modal classification</title>',
           '<desc id="desc">Quartz at the apex, alkali feldspar left, plagioclase right. Numbered sample marks correspond to the ledger.</desc>',
           '<style>text{font-family:system-ui,sans-serif;fill:#1a383a}.cap{font-size:13px;letter-spacing:1.3px}.axis{font-size:13px;fill:#436465}.id{font-size:13px;font-weight:650}.sample{font-size:16px;font-weight:650}</style>',
           f'<rect width="1100" height="{height}" fill="#faf9f3"/>']
    def label(x,y,value,cls='axis',anchor='start',extra=''):
        doc.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" class="{cls}" {extra}>{escape(str(value))}</text>')
    def line(p1,p2,color):
        doc.append(f'<path d="M{p1[0]:.2f} {p1[1]:.2f} L{p2[0]:.2f} {p2[1]:.2f}" stroke="{color}" fill="none"/>')
    label(48,37,'PETROLOGY  /  MODAL CLASSIFICATION','cap')
    label(48,83,'Plutonic fieldcard',extra='style="font: bold 40px Georgia,serif"')
    label(48,110,'QAP upper triangle  ·  measured modal proportions  ·  M < 90%')
    line((48,125),(1052,125),'#a0b2a8')
    palettes = ('#d9e1d0','#d3e0d7','#d2e2e0','#dfded8','#e9dbc9')
    for bi,(lo,hi,fields) in enumerate(BANDS):
        edges = CUTS if len(fields)>1 else (0,100)
        for index,(left,right,field) in enumerate(zip(edges,edges[1:],fields)):
            points = [pos(lo,left),pos(lo,right),pos(hi,right),pos(hi,left)]
            vertices = ' '.join(f'{x:.3f},{y:.3f}' for x,y in points)
            shade = palettes[index] if len(fields)>1 else ('#d9d6d1' if bi==3 else '#c5c9bd')
            doc.append(f'<polygon points="{vertices}" fill="{shade}" stroke="#58716a" stroke-width="1.05"/>')
            h = (lo+hi)/2 if field!='1a' else 93
            x,y = pos(h,(left+right)/2)
            label(x,y+4,field,'id','middle')
    for q in (5,20,60,90):
        x,y = pos(q,100)
        label(x-8,y+4,str(q),'axis','end')
    label(*pos(100,50),'Q','sample','middle',extra='dy="-7"')
    label(45,716,'A','sample')
    label(704,716,'P','sample')
    for r in CUTS[1:-1]:
        x,y = pos(0,r)
        label(x,y+21,r,'axis','middle')
    label(378,750,'A / (A + P)   ·   percent','axis','middle')
    label(48,800,'Field numbers follow BGS RR 99–06, figures 11 and 12.   * = quartz-bearing subfield.')
    line((730,150),(730,height-48),'#b6c4ba')
    label(756,175,'SAMPLE REGISTER','cap')
    label(756,204,f'{len(plotted)} plotted   /   {len(cards)} received')
    occupied = []
    for n,card in enumerate(plotted,1):
        q = float(Fraction(card['QAP_percent_exact']['Q']))
        r = float(Fraction(card['A_of_feldspars_percent_exact'] or '0'))
        x,y = pos(q,r)
        # Displace index labels while keeping the point itself at its true position.
        candidates = ((x+dx,y+dy) for radius in (14,28,43,60,78,98)
                      for dx,dy in ((radius,-radius),(radius,radius),(-radius,-radius),(-radius,radius),(0,-radius),(0,radius)))
        tx,ty = next((pt for pt in candidates if all(abs(pt[0]-ox)>20 or abs(pt[1]-oy)>18
                                                    for ox,oy in occupied)),(x+10,y-15))
        occupied.append((tx,ty))
        line((x,y),(tx,ty),'#a24029')
        doc.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="#a24029" stroke="white"><title>{escape(card["sample_id"])}</title></circle>')
        doc.append(f'<circle cx="{tx:.2f}" cy="{ty:.2f}" r="9.2" fill="#8e3928"/>')
        label(tx,ty+3.5,n,anchor='middle',extra='style="fill:white;font-size:10px;font-weight:bold"')
        ly = 241+(n-1)*49
        ident = card['sample_id']
        display = ident if len(ident)<=26 else ident[:25]+'…'
        label(757,ly,f'{n:02d}   {display}','sample')
        names = ' / '.join(card['names'])
        caption = names if len(names)<=37 else 'fields '+', '.join(card['fields'])+' · see JSON for names'
        label(757,ly+20,caption)
        uncertainty = card.get('rounding', {})
        possible = uncertainty.get('possible_fields', [])
        if uncertainty.get('crosses_boundary') or (uncertainty and possible != card['fields']):
            label(757,ly+36,'Rounding: ' + ', '.join(possible or ['outside QAP']))
        elif uncertainty.get('crosses_scope_boundary'):
            label(757,ly+36,'Rounding reaches M = 90%')
    if not plotted:
        label(756,243,'See per-sample reasons in the JSON archive.')
    return '\n'.join([*doc,'</svg>',''])
