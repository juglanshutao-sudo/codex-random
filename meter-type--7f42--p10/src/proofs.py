"""Two A4 proof sheets, typeset from actual APER instances embedded in the PDF."""
from io import BytesIO
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as ReportFont
from spacing import KERN

ROOT = Path(__file__).resolve().parents[1]
INK = HexColor('#21251f')
BLUE = HexColor('#173cbb')
PAPER = HexColor('#f5f1e7')
W,H = A4


def fonts():
    for val in (0,45,100):
        f = instantiateVariableFont(TTFont(ROOT/'fonts/MeterType-Variable.ttf'), {'APER':val}, inplace=True)
        # ReportLab indexes embedded faces by PostScript name.
        for r in f['name'].names:
            if r.nameID == 6:
                r.string = ('MeterTypeProof'+str(val)).encode(r.getEncoding())
        buf=BytesIO()
        f.save(buf)
        buf.seek(0)
        pdfmetrics.registerFont(ReportFont('MT'+str(val),buf))


def line(c, text, x, y, size, font, color=INK, maxwidth=W-76):
    size = min(size, size*maxwidth / max(1,pdfmetrics.stringWidth(text,font,size)))
    c.setFillColor(color)
    c.setFont(font,size)
    if not font.startswith('MT'):
        c.drawString(x,y,text)
        return
    # ReportLab's basic drawString does not apply GPOS. Place each run with
    # the font's own pair adjustments, preserving embedded selectable text.
    start = 0
    for i in range(1, len(text)):
        kern = KERN.get(text[i-1], {}).get(text[i], 0)
        if kern:
            run = text[start:i]
            c.drawString(x,y,run)
            x += pdfmetrics.stringWidth(run,font,size) + size*kern/1000
            start = i
    c.drawString(x,y,text[start:])


def base(c, n, name):
    c.setFillColor(PAPER)
    c.rect(0,0,W,H,fill=1,stroke=0)
    line(c,'Meter Type',38,H-47,23,'Times-Roman')
    line(c,f'{n:02d} / 02',W-87,H-40,9,'Courier')
    c.setStrokeColor(INK)
    c.line(38,H-65,W-38,H-65)
    line(c,name,38,H-91,10,'Courier')
    c.line(38,47,W-38,47)
    line(c,'METER TYPE STUDIO   /   VARIABLE STENCIL EDITION',38,30,8,'Courier')


def make():
    fonts()
    out=ROOT/'proofs/Meter-Type-Proofs.pdf'
    c=Canvas(str(out),pagesize=A4,invariant=1)
    c.setTitle('Meter Type | Variable stencil proofs')
    c.setAuthor('Meter Type Studio')
    base(c,1,'PLATE I     APERTURE PROGRESSION')
    for pos,(val,label) in enumerate([(0,'Scribe'),(45,'Gauge'),(100,'Vent')]):
        top=H-132-pos*205
        line(c,f'{label.upper()}    APER {val:03}',38,top,11,'Courier',BLUE)
        line(c,'BAY 08',38,top-95,119,'MT'+str(val))
        line(c,'O0  I1  S5  G6  B8',38,top-144,33,'MT'+str(val))
        c.setStrokeColor(HexColor('#b0b0a4'))
        c.line(38,top-166,W-38,top-166)
    c.showPage()
    base(c,2,'PLATE II    GAUGE / APER 045')
    for i,row in enumerate(['ABCDEFG','HIJKLMN','OPQRSTU','VWXYZ','0123456789']):
        line(c,row,38,H-194-81*i,86,'MT45')
    line(c,'SIGNAGE / PUNCTUATION',38,275,10,'Courier',BLUE)
    line(c,".,:;!?-–—/()[]",38,222,48,'MT45')
    line(c,"+=#%&'\"→←°",38,159,48,'MT45')
    line(c,'At 18 pt',38,109,10,'Courier',BLUE)
    line(c,'PLATFORM 5 → NORTH GATE / 04:38',38,78,18,'MT45')
    c.showPage()
    c.save()
    print(out)

if __name__=='__main__':
    make()
