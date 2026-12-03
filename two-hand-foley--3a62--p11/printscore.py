"""Reflowable performer score, bench map and changeover notes."""
from itertools import groupby
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


INK='#17382f'
GREEN='#e9f0eb'
GOLD='#ad502a'
MUTED='#445b50'
W=539


def sec(ms):
    return f'{ms/1000:.3f}'.rstrip('0').rstrip('.') or '0'


def ranges(times):
    """Losslessly compress a sorted list of options on the 250 ms grid."""
    if not times:
        return 'none'
    groups=[]
    low=high=times[0]
    for t in times[1:]:
        if t==high+250:
            high=t
        else:
            groups.append((low,high))
            low=high=t
    groups.append((low,high))
    return ', '.join(sec(a) if a==b else sec(a)+' to '+sec(b) for a,b in groups)


def render_pdf(score, rows, dest, rehearsal):
    root=Path(reportlab.__file__).parent/'fonts'
    for face, filename in [('Desk','Vera.ttf'),('DeskBold','VeraBd.ttf'),('DeskItalic','VeraIt.ttf')]:
        if face not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(face,str(root/filename)))
    def para(s,size=9,face='Desk',color=INK,leading=None):
        style=ParagraphStyle('desk',fontName=face,fontSize=size,leading=leading or size+2,textColor=colors.HexColor(color),
                             spaceAfter=0,spaceBefore=0,splitLongWords=True)
        glyphs=pdfmetrics.getFont(face).face.charToGlyph
        def variant(ch):
            cp=ord(ch)
            if ch.isspace() or cp in glyphs:
                return face
            if 0x3000<=cp<=0x303F or 0x3400<=cp<=0x9FFF or 0xFF01<=cp<=0xFF60:
                return 'STSong-Light'
            raise ValueError(f'print font lacks {ch!r} (U+{cp:04X}); replace this glyph before exporting')
        runs=[]
        for family, letters in groupby(str(s),key=variant):
            txt=escape(''.join(letters)).replace('\n','<br/>')
            if family!=face:
                if family not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(UnicodeCIDFont(family))
                txt=f'<font name="{family}">{txt}</font>'
            runs.append(txt)
        return Paragraph(''.join(runs),style)
    def heading(tag,title,sub):
        return [para(tag,8,'DeskBold',GOLD),Spacer(1,7),para(title,27,'DeskBold',leading=31),
                Spacer(1,4),para(sub,11,'DeskItalic',MUTED),Spacer(1,13)]
    def table(values,widths,header=True,pad=4):
        style=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),3),
               ('RIGHTPADDING',(0,0),(-1,-1),3),('TOPPADDING',(0,0),(-1,-1),pad),
               ('BOTTOMPADDING',(0,0),(-1,-1),pad),
               ('ROWBACKGROUNDS',(0,int(header)),(-1,-1),[colors.HexColor(GREEN),colors.white])]
        if header:
            style.append(('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor(MUTED)))
        return Table(values,colWidths=widths,repeatRows=int(header),splitByRow=1,splitInRow=1,
                     style=TableStyle(style),hAlign='LEFT')
    def heads(fields):
        return [para(x,7,'DeskBold',MUTED,9) for x in fields]
    def group(*items):
        return list(items)
    doc=SimpleDocTemplate(str(dest),pagesize=A4,leftMargin=22,rightMargin=22,topMargin=22,bottomMargin=35,
                          title=score['title']+' | Performance score',invariant=True)
    flow=heading('PERFORMANCE SCORE   /   ONE PLAYER',score['title'],score['subtitle'])
    flow.extend([para('Watch in seconds. Reach at TAKE, begin at HIT, damp at STOP and park by FREE. LR means both hands. Stroke offsets are seconds after HIT.',9),
                 Spacer(1,9)])
    cues={c['id']:c for c in score['cues']}
    values=[heads(['TAKE','HIT','STOP','FREE','HAND','STATION / CUE','GESTURE / STROKE OFFSETS (s)'])]
    for r in rows:
        c=cues[r['id']]
        p=score['props'][r['prop']]
        values.append([*[para(sec(r[k]),9,'DeskBold' if k=='hit' else 'Desk') for k in ('take','hit','stop','free')],
                       para(r['hand'],9,'DeskBold',GOLD),
                       group(para(p['station']+'  '+p['short'],9,'DeskBold'),para(c['id']+'  '+c['name'],7.7,'Desk',MUTED)),
                       group(para(c['action'],9),para(' / '.join(sec(v) for v in c['strokes']),7.7,'Desk',MUTED))])
    flow.append(table(values,[41,41,41,41,34,117,224],pad=4))
    flow.append(PageBreak())
    flow+=heading('BENCH PLAN   /   SET BEFORE PLAYING','The night desk','View from your seat. Keep each marked station in easy reach.')
    flow.extend([para(score['story'],12),Spacer(1,14),para('FAR EDGE',8,'DeskBold',GOLD),Spacer(1,3)])
    props=score['props']
    by_position={(p['x'],p['y']):p for p in props.values()}
    grid=[]
    for y in (1,0):
        cells=[]
        for x in range(3):
            p=by_position.get((x,y))
            cells.append(group(para(p['station'],18,'DeskBold',GOLD),para(p['short'],10,'DeskBold')) if p else '')
        grid.append(cells)
    gridtable=table(grid,[W/3]*3,False,9)
    gridtable.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor(GREEN)),('INNERGRID',(0,0),(-1,-1),2,colors.white)]))
    flow.extend([gridtable,Spacer(1,4),para('SEATED PLAYER   /   NEAR EDGE',8,'DeskBold',GOLD),Spacer(1,12)])
    values=[heads(['STATION','SETUP / RETURN INSTRUCTIONS'])]
    for p in props.values():
        values.append([para(p['station']+'  '+p['name'],9,'DeskBold'),para(p['note'],9)])
    flow.extend([table(values,[181,358]),Spacer(1,12),para('SCENE LANDMARKS',8,'DeskBold',GOLD),Spacer(1,4)])
    sections=[heads(['TIME (s)','SCENE','DIRECTION'])]
    for s in score['sections']:
        sections.append([para(sec(s['start'])),para(s['name'],9,'DeskBold'),para(s['direction'])])
    flow.append(table(sections,[51,145,343]))
    flow.append(PageBreak())
    flow+=heading('REHEARSAL NOTES   /   BEFORE THE FIRST RUN','Moving between props','Trace each hand separately. Read the narrowest changes first.')
    travel=rehearsal['reach_ms_per_cell']
    flow.extend([para(f'This edition reserves at least {sec(travel)} s per adjacent bench cell. Count horizontal and vertical steps. '
                      'Gap runs from parking the first prop to reaching for the next one. Spare is the gap left after travel. '
                      'Pickup time then runs from TAKE to HIT. A zero spare calls for a physical timing check.'),
                 Spacer(1,10),para('TIME WINDOWS WITH OTHER CUES HELD FIXED',8,'DeskBold',GOLD),Spacer(1,4)])
    for key, win in rehearsal['fixed_neighbour_windows'].items():
        row=next(r for r in rows if r['id']==key)
        flow.append(para(f'{key}  {cues[key]["name"]}   |   requested {sec(win["target"])} s; printed {sec(row["hit"])} s. '
                         f'Playable on the 0.25 s grid: {ranges(win["playable"])} s.'))
    if not rehearsal['fixed_neighbour_windows']:
        flow.append(para('All written onsets are fixed.'))
    flow.extend([Spacer(1,12),para('CHANGEOVERS BY SPARE TIME (seconds)',8,'DeskBold',GOLD),Spacer(1,4)])
    changes=[heads(['HAND','CUES','STATIONS','FREE','TAKE','GAP','TRAVEL','SPARE','NEXT HIT'])]
    for t in sorted(rehearsal['transitions'],key=lambda t:(t['spare'],t['take'],t['hand'])):
        changes.append([para(t['hand'],9,'DeskBold',GOLD),para(t['previous']+' / '+t['cue']),
                        para(t['origin']+' to '+t['destination']),
                        *[para(sec(t[k]),9,'DeskBold' if k=='spare' else 'Desk') for k in ('freed','take','gap','required','spare','hit')]])
    flow.extend([table(changes,[40,61,79,59,59,59,60,59,63],pad=4),Spacer(1,12),
                 para('The WAV is a synthesized timing guide. Rehearse these changes with your own objects, stopwatch and bench.',9,'DeskItalic',MUTED)])
    def footer(canvas,document):
        canvas.setStrokeColor(colors.HexColor(GREEN)); canvas.line(28,26,567,26)
        canvas.setFont('Desk',7); canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(28,14,'DEAD LETTER OFFICE    /    PERFORMER COPY')
        canvas.drawRightString(567,14,f'{sec(score["length"])} s     /     {document.page}')
    doc.build(flow,onFirstPage=footer,onLaterPages=footer)
