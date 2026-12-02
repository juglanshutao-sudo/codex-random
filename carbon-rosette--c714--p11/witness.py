"""Lay out a process plate around one actual punch and its layer intersections."""
from xml.sax.saxutils import escape

from letterpress import label, mix, path, text, SERIF, SANS
from paper import die


def fitted(polygons, box):
    x, y, width, height = box
    points = [p for poly in polygons for p in poly]
    xs, ys = zip(*points)
    left, right, low, high = min(xs), max(xs), min(ys), max(ys)
    k = min(width/max(right-left, 1e-8), height/max(high-low, 1e-8))
    cx = x+width/2-(left+right)*k/2
    cy = y+height/2+(low+high)*k/2
    return f'translate({cx:.5f} {cy:.5f}) scale({k:.6f} {-k:.6f})'


def witness_svg(score, stages, fragments, follow):
    ink = score['palette']
    mount, typ, paper = ink['mount'], ink['type'], ink['paper']
    accent = '#bd4128'
    all_dies = [die(*p) for p in score['punches']]
    picked = all_dies[follow-1]
    hits = [p for p in fragments if p['punch']==follow]
    partial = sum(p['fraction'] < .999999 for p in hits)
    def shape(poly, color, edge='', width=1):
        line = f' stroke="{edge}" stroke-width="{width}" vector-effect="non-scaling-stroke"' if edge else ''
        return f'<path d="{path(poly)}" fill="{color}"{line}/>'
    def group(transform, contents):
        return f'<g transform="{transform}">'+''.join(contents)+'</g>'
    def rule(y):
        return f'<path d="M54 {y}H746" fill="none" stroke="{typ}" stroke-width=".8"/>'
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="252mm" viewBox="0 0 800 1008" role="img">',
           '<title>'+escape(score['title'])+f' · Witness for punch {follow}</title>',
           '<defs><clipPath id="packet-panel"><rect x="54" y="417" width="335" height="302"/></clipPath></defs>',
           f'<rect width="800" height="1008" fill="{mount}"/>',f'<g fill="{typ}">',
           label(54,45,'CARBON ROSETTE  /  FOLDED PAPER'),label(746,45,'PLATE '+score['number']+'c','text-anchor="end"'),rule(63),
           text(51,141,'One incision',70,SERIF,'font-style="italic" letter-spacing="-3"'),
           label(746,139,f'PUNCH {follow:02d}','text-anchor="end"'),rule(171),
           label(54,198,'01   THE FOLD SEQUENCE')]
    # Fixed coordinate window across frames preserves the amount and direction of contraction.
    field = [f.poly for stage in stages for f in stage]
    width = 692/len(stages)
    for i, stage in enumerate(stages):
        x = 54+i*width
        cropped = fitted(field,(x+7,220,width-14,110))
        out.append(group(cropped,(shape(f.poly,mix(mount, paper, .28 + .5*(j+1)/len(stage)),typ,.65)
                                  for j,f in enumerate(stage))))
        out.append(label(round(x+width/2),354,'SHEET' if not i else f'FOLD {i}','text-anchor="middle"'))
    out.extend([rule(378),label(54,404,'02   FOLDED PACKET'),label(411,404,'03   OPEN SHEET')])
    final = stages[-1]
    packet = [shape(f.poly,mix(mount, paper,.18+.33*(j+1)/len(final)),typ,.85) for j,f in enumerate(final)]
    packet.extend(shape(d,'none',typ,.85) for d in all_dies)
    packet.append(shape(picked,accent,typ,1))
    # Include the selected die even when outside the packet so a miss remains legible.
    out.append('<g clip-path="url(#packet-panel)">')
    out.append(group(fitted([f.poly for f in final]+[picked],(59,430,316,276)),packet))
    out.append('</g>')
    open_sheet = [shape(f.source(f.poly),mix(mount,paper,.06 if f.history.count('1')%2 else .16),typ,.65) for f in final]
    open_sheet.extend(shape(p['source'],mix(mount,paper,.33)) for p in fragments)
    open_sheet.extend(shape(p['source'],accent,typ,.55) for p in hits)
    out.append(group(fitted([f.source(f.poly) for f in final],(413,428,332,286)),open_sheet))
    out.extend([text(54,742,f'Die {follow:02d} · '+score['punches'][follow-1][0],19,SERIF,'font-style="italic"'),
                text(411,742,f'{len(hits)} face intersections',19,SERIF,'font-style="italic"'),rule(770),
                label(54,797,'04   PORTION OF THE DIE ON EACH FACE')])
    # Samples span the observed coverage range if the layer count exceeds the row.
    ordered = sorted(hits,key=lambda p:(p['fraction'],p['layer']))
    visible = [ordered[round(i*(len(ordered)-1)/7)] for i in range(8)] if len(ordered)>8 else ordered
    for i, piece in enumerate(visible):
        x = 54 + i*(692/max(1,len(visible)))
        w = 692/max(1,len(visible))
        out.append(group(fitted([picked],(x+11,820,w-22,59)),[shape(picked,'none',typ,1.2),shape(piece['folded'],accent)]))
        out.append(label(round(x+w/2),903,piece['layer'],'text-anchor="middle"'))
        out.append(text(round(x+w/2),924,f'{100*piece["fraction"]:.1f}%',13,SANS,'text-anchor="middle"'))
    if not hits:
        out.append(text(54,871,'The die missed every layer.',24,SERIF,'font-style="italic"'))
    summary = f'{len(hits)} HIT  /  {partial} PARTIAL'
    if len(hits)>8: summary += '  /  8 SAMPLED'
    out.extend([rule(959),label(54,983,score['title'].upper()),label(746,983,summary,'text-anchor="end"'),'</g></svg>'])
    return '\n'.join(out)+'\n'
