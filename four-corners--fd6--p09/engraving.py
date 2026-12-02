"""A two-page singer's edition. Distances are printer points, degrees are movable."""
import json
import math
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from music import ROOT, ENTRIES, KEYS, PARTS, staff_step, syllable

INK = HexColor('#18221e')
MUTED = HexColor('#465a50')
ACCENT = HexColor('#8c3b28')
RULE = HexColor('#77877e')
GLYPHS = json.loads((ROOT / 'assets/glyphs.json').read_text())
SPACE = 6.4
SECTIONS = ['Gather', 'Across the square', 'Interlace', 'Come home']


def label(c, x, y, s, font='Helvetica', size=9, color=INK, anchor='left'):
    c.setFillColor(color)
    c.setFont(font, size)
    getattr(c, {'left': 'drawString', 'right': 'drawRightString',
                'center': 'drawCentredString'}[anchor])(x, y, s)


def glyph(c, name, x, y, scale):
    path = c.beginPath()
    for op, *args in GLYPHS[name]:
        points = [(x if i % 2 == 0 else y) + a * scale for i, a in enumerate(args)]
        getattr(path, {'m':'moveTo', 'l':'lineTo', 'c':'curveTo', 'z':'close'}[op])(*points)
    c.setFillColor(INK)
    c.drawPath(path, fill=1, stroke=0)


def head(c, x, y, name, filled, down=False, whole=False):
    w, h = (5.3 if whole else 4.35), 3.05
    c.setStrokeColor(INK)
    c.setFillColor(INK if filled else white)
    c.setLineWidth(1.05)
    if name == 'sol':
        c.ellipse(x-w, y-h, x+w, y+h, stroke=1, fill=1)
    elif name == 'la':
        c.rect(x-w, y-h, 2*w, 2*h, stroke=1, fill=1)
    else:
        path = c.beginPath()
        if name == 'fa':
            pts = [(-w,-h), (w,h), (w,-h)]
            if down:
                pts = [(-a,-b) for a,b in pts]
        else:
            pts = [(-w,0), (0,h+.5), (w,0), (0,-h-.5)]
        path.moveTo(x+pts[0][0], y+pts[0][1])
        for dx,dy in pts[1:]:
            path.lineTo(x+dx,y+dy)
        path.close()
        c.drawPath(path, stroke=1, fill=1)


def draw_note(c, x, base, lyric_y, part, key, n):
    step = staff_step(n.degree, part, key)
    y = base + step * SPACE/2
    c.setStrokeColor(INK)
    c.setLineWidth(.74)
    for ledger in list(range(-2, step-1, -2)) + list(range(10, step+1, 2)):
        line_y = base+ledger*SPACE/2
        c.line(x-6, line_y, x+6, line_y)
    down = step >= 4
    shape = syllable(n.degree)
    if n.ticks != 8:
        offset = -4.2 if down else 4.2
        stem = -21 if down else 21
        c.setLineWidth(.95)
        c.line(x+offset, y, x+offset, y+stem)
        if n.ticks == 1:
            sign = -1 if down else 1
            a, b = x+offset, y+stem
            p = c.beginPath()
            p.moveTo(a,b)
            p.curveTo(a+1,b-sign*5,a+11,b-sign*9,a+4,b-sign*15)
            p.curveTo(a+8,b-sign*8,a+2,b-sign*8,a,b-sign*5)
            p.close()
            c.setFillColor(INK)
            c.drawPath(p,stroke=0,fill=1)
    head(c,x,y,shape,n.ticks < 4,down,n.ticks == 8)
    if n.ticks == 3:
        c.setFillColor(INK)
        c.circle(x+7.4,y+(SPACE/2 if step%2 == 0 else 0),1.0,stroke=0,fill=1)
    label(c,x,lyric_y,shape,'Times-Italic',10,anchor='center')


def draw_clef_key(c, base, part, key, first):
    is_bass = part == 'bass'
    # The clef's swirl or pair of dots anchors the G or F line.
    x = 68
    if is_bass:
        glyph(c,'f',x,base+.46,.0291)
    else:
        glyph(c,'g',x,base+.7,.0227)
        if part == 'tenor':
            label(c,x+7.6,base-19.5,'8','Times-Bold',11,anchor='center')
    count = KEYS[key][1]
    steps = ([8,5,9,6,3,7,4] if count > 0 else [4,7,3,6,2,5,1])
    for i, step in enumerate(steps[:abs(count)]):
        yy = base + (step-(2 if is_bass else 0))*SPACE/2
        if count > 0:
            glyph(c,'sharp',92+i*7,yy-3.2,.017)
        else:
            glyph(c,'flat',93+i*7,yy-2.1,.020)
    if first:
        x = 102+abs(count)*7
        for dy in [1.1,13.0]:
            label(c,x,base+dy,'4','Times-Bold',16,anchor='center')


def onset_positions(bar, width):
    """Give short notes breathing room while aligning shared beats on all staves."""
    onsets = sorted({n.onset for notes in bar.values() for n in notes} | {8})
    weights = [math.sqrt(b-a) for a, b in zip(onsets, onsets[1:])]
    unit = (width-12) / sum(weights)
    x = 11
    result = {}
    for onset, weight in zip(onsets, weights):
        result[onset] = x
        x += weight*unit
    return result


def system(c, bars, key, section, top):
    start = section*4
    bottom = top - 3*64 - 4*SPACE
    first = section == 0
    left = 99 + abs(KEYS[key][1])*7 + (14 if first else 0)
    right = 579
    cell = (right-left)/4
    columns = [onset_positions(bar, cell) for bar in bars[start:start+4]]
    title_y = top + (40 if section % 2 == 0 else 33)
    label(c,33,title_y,SECTIONS[section],'Times-Bold',16,ACCENT)
    label(c,right,title_y,f'BARS {start+1:02} – {start+4:02}','Helvetica-Bold',8,MUTED,'right')
    for j in range(4):
        bar_no = start+j+1
        name = next((p.upper() for p,m in ENTRIES.items() if m == bar_no), '')
        label(c,left+cell*j+4,top+19,f'{bar_no}   {name}' if name else str(bar_no),
              'Helvetica-Bold',7.5,ACCENT if name else MUTED)
    for row, part in enumerate(PARTS):
        base = top - row*64 - 4*SPACE
        if part == 'tenor' and KEYS[key][0] <= 52:
            base -= 4
        label(c,33,base+9,part.capitalize(),'Times-Bold' if part == 'tenor' else 'Times-Roman',11)
        c.setStrokeColor(RULE)
        c.setLineWidth(.42)
        for k in range(5):
            c.line(67,base+k*SPACE,right,base+k*SPACE)
        draw_clef_key(c,base,part,key,first)
        low = min((staff_step(n.degree,part,key) for bar in bars[start:start+4]
                   for n in bar[part] if n.degree is not None), default=0)
        lyric_y = base + min(-21, low*SPACE/2-14)
        for j in range(4):
            at = left+j*cell
            for n in bars[start+j][part]:
                if n.degree is None:
                    c.setFillColor(INK)
                    c.rect(at+.5*cell-4.2,base+3*SPACE-3.6,8.4,3.6,stroke=0,fill=1)
                else:
                    x = at + columns[j][n.onset]
                    draw_note(c,x,base,lyric_y,part,key,n)
            c.setStrokeColor(INK)
            c.setLineWidth(.7)
            c.line(at+cell,base,at+cell,base+4*SPACE)
            if start+j == 15:
                c.setLineWidth(2.7)
                c.line(right-1.1,base,right-1.1,base+4*SPACE)
                c.setLineWidth(.7)
                c.line(right-4.8,base,right-4.8,base+4*SPACE)
    c.setStrokeColor(MUTED)
    c.setLineWidth(.65)
    c.line(67, bottom, 67, top)


def make_pdf(path,bars,key,bpm):
    c = canvas.Canvas(str(path),pagesize=(612,792),invariant=1)
    c.setTitle('Four Corners • a four-shape fuging tune')
    c.setAuthor('Codex Music Workshop')
    for page in range(2):
        label(c,33,755,'SINGING EDITION','Helvetica-Bold',8.5,ACCENT)
        label(c,579,755,'FOUR-SHAPE  /  MAJOR','Helvetica-Bold',8.5,MUTED,'right')
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.15)
        c.line(33,746,579,746)
        label(c,32,712,'Four Corners','Times-Bold',39)
        label(c,34,692,'A wordless fuging tune for four voices','Times-Italic',15)
        for i,name in enumerate(('fa','sol','la','mi')):
            x = 438+40*i
            head(c,x,722,name,True)
            label(c,x,705,name,'Times-Italic',10,anchor='center')
        label(c,579,692,f'{key[:-1]} major   /   quarter = {bpm}','Helvetica',10,MUTED,'right')
        system(c,bars,key,page*2,622)
        system(c,bars,key,page*2+1,315)
        c.setStrokeColor(RULE)
        c.setLineWidth(.6)
        c.line(33,57,579,57)
        message = ('Sing the shapes. In bars 5–8, listen for each answering voice.'
                   if page == 0 else 'Let the held chord ring for four full beats.')
        label(c,33,40,message,'Times-Italic',11)
        label(c,579,40,f'{page+1} / 2','Helvetica-Bold',9,MUTED,'right')
        c.showPage()
    c.save()
