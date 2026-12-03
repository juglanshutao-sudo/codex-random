"""Offset cutting templates. The contact side of the lid faces the observer before turning."""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from geometry import outline


def svg_source(path,item,strokes,size):
    w,h = size
    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
                f'<title>{escape(item["title"])}</title>']
    for s in strokes:
        coords = ' '.join(f'{x:.3f},{y:.3f}' for x,y in s.points)
        elements.append(f'<polyline id="{escape(s.name)}" data-sign="{s.sign}" points="{coords}" fill="none" stroke="{"#596653" if s.sign>0 else "#ab5e44"}" stroke-linecap="round" stroke-linejoin="round" stroke-width="{s.width}"/>')
    Path(path).write_text('\n'.join(elements+['</svg>'])+'\n')


def make_pdf(path,item,strokes,size,paper,gap,lid_shifts=None,trial_caption=None):
    canvas = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(f'The Cloth Remembers | {item["english"]} | body and lid')
    sheet_w,sheet_h = 210,297
    aw,ah = size
    ox,oy = (sheet_w-aw)/2,(sheet_h-ah)/2
    def line(x,y,x2,y2):
        canvas.line(x*mm,(sheet_h-y)*mm,x2*mm,(sheet_h-y2)*mm)
    def label(x,y,string,face='Helvetica',points=8):
        canvas.setFont(face,points)
        canvas.drawString(x*mm,(sheet_h-y)*mm,string)
    for lid in (False,True):
        side = 'B / LID' if lid else 'A / BED'
        color = HexColor('#29382f')
        canvas.setFillColor(color)
        canvas.setStrokeColor(color)
        label(15,17,'THE CLOTH REMEMBERS',points=9)
        label(15,32,item['english'],'Times-Roman',23)
        label(15,43,f'{item["id"]}     {side}     CONTACT FACE UP', 'Helvetica-Bold',9)
        label(15,50,'Turn lid left-to-right to close.' if lid else 'Keep this face upwards. Lay the paper on it.')
        label(15,56,f'Sheet A4   /   Paper {paper:.2f} mm   /   Socket allowance {gap:.2f} mm per edge')
        # Asymmetric hole triangle. The dotted corner marks delimit the finished paper.
        for x,y in [(14,68),(190,73),(18,234)]:
            x=sheet_w-x if lid else x
            canvas.setLineWidth(.13*mm)
            canvas.circle(x*mm,(sheet_h-y)*mm,.8*mm)
            line(x-2,y,x+2,y)
            line(x,y-2,x,y+2)
        canvas.setLineWidth(.12*mm)
        for x,sx in [(ox,-1),(ox+aw,1)]:
            for y,sy in [(oy,-1),(oy+ah,1)]:
                line(x+sx,y,x+sx*4,y)
                line(x,y+sy,x,y+sy*4)
        for s in strokes:
            ridge = (s.sign < 0) if lid else (s.sign > 0)
            perimeter = outline(s,s.width/2+(0 if ridge else gap))
            if lid and lid_shifts:
                perimeter = perimeter + lid_shifts[s.name]
            pts = [(210-ox-x if lid else ox+x, oy+y) for x,y in perimeter]
            shape = canvas.beginPath()
            x,y=pts[0]
            shape.moveTo(x*mm,(sheet_h-y)*mm)
            for x,y in pts[1:]:
                shape.lineTo(x*mm,(sheet_h-y)*mm)
            shape.close()
            canvas.setFillColor(HexColor('#a1b2a6' if ridge else '#faf5e9'))
            canvas.setStrokeColor(HexColor('#263c32' if ridge else '#754a36'))
            canvas.setLineWidth(.13*mm)
            canvas.drawPath(shape,stroke=1,fill=1)
        canvas.setFillColor(color)
        label(15,246,'DARK      Paste a raised narrow strip here. Cut a donor from a second copy.')
        label(15,252,'PALE       Cut this opening through the face sheet. Mount face sheet on flat backing.')
        label(15,258,'PUNCH   The three crosses register the contact faces. Align sheet at four corner ticks.')
        if trial_caption:
            label(15,264,trial_caption,points=8)
        if item['id']=='04':
            label(15,264,'TRIAL     Top to bottom 1.5 / 2.0 / 2.8 mm. First group is recessed on the print.')
        canvas.setStrokeColor(color)
        canvas.setLineWidth(.23*mm)
        line(15,275,65,275)
        for i in range(11):
            x=15+5*i
            line(x,275,x,275-(3 if i%2==0 else 1.5))
        label(15,282,'50 mm   |   Print at 100% / actual size',points=8)
        canvas.showPage()
    canvas.save()
