"""Workshop additions: actual plate details and a full-size fold coupon."""
from io import BytesIO

import fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader

PAGE_H = 297
INK, RED, SLATE = '#283331', '#a33b24', '#566c69'
RECTO, EDGE, VERSO = '#dfac6a', '#729c93', '#354e69'


def workshop_pages(c,directory,spec):
    def text(x,y,words,size=10,color=INK,font='Helvetica'):
        c.setFont(font,size)
        c.setFillColor(HexColor(color))
        c.drawString(x*mm,(PAGE_H-y)*mm,words)
    def rule(x1,y1,x2,y2,color=INK,width=.5):
        c.setStrokeColor(HexColor(color));c.setLineWidth(width)
        c.line(x1*mm,(PAGE_H-y1)*mm,x2*mm,(PAGE_H-y2)*mm)
    def rect(x,y,w,h,color):
        c.setFillColor(HexColor(color))
        c.rect(x*mm,(PAGE_H-y-h)*mm,w*mm,h*mm,fill=1,stroke=0)
    def heading(kicker,title,sub):
        text(16,16,kicker,9,RED)
        text(16,32,title,28,INK,'Times-Roman')
        text(16,44,sub)
        rule(16,50,194,50)
    def detail(page,source,x,y,zoom):
        r=fitz.Rect(*(v*mm for v in source))
        pm=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=r,alpha=False)
        w,h=source[2]-source[0],source[3]-source[1]
        c.drawImage(ImageReader(BytesIO(pm.tobytes('png'))),x*mm,(PAGE_H-y-h*zoom)*mm,
                    w*zoom*mm,h*zoom*mm)
        c.setStrokeColor(HexColor('#adb9b1'));c.setLineWidth(.4)
        c.rect(x*mm,(PAGE_H-y-h*zoom)*mm,w*zoom*mm,h*zoom*mm,stroke=1,fill=0)
    heading('ASSEMBLY SHEET   /   LEAF 001','Read the first plate',
            'These enlargements come from leaf 001 in this edition of leaves.pdf.')
    x,y0,x1,y1=spec['records'][0]['rect_mm']
    top=y0+spec['band_mm']-spec['depth_mm']
    f1=y0+spec['band_mm']
    f2=f1+spec['stock_mm']
    with fitz.open(directory/'leaves.pdf') as doc:
        page=doc[0]
        text(16,64,'A    Corner: cut the net',16,INK,'Times-Roman')
        detail(page,(x-4,top-4,x+26,top+9),16,70,3)
        text(111,82,'3x   /   HEAD end',10,RED)
        text(111,92,'Follow each pair of black marks',10)
        text(111,99,'through the open corner. These',10)
        text(111,106,'two directions are trim axes.',10)
        text(16,131,'B    Fore-edge: score twice',16,INK,'Times-Roman')
        detail(page,(x-5.5,f1-2.5,x+9,f2+2.5),16,138,6)
        text(111,147,'6x   /   same HEAD end',10,RED)
        text(111,157,'Two parallel red ticks sit outside',10)
        text(111,164,'the coloured band. The longer tick',10)
        text(111,171,'is the recto fold; the shorter tick',10)
        text(111,178,'is the verso fold. Score before cutting.',10)
    text(16,200,'C    Fold around the long edge of the core',16,INK,'Times-Roman')
    text(16,210,'Start ink-side down. Place the core against the blank reverse of the recto panel.')
    text(16,217,'Its 132 mm edge follows the long tick line. Bend the small edge panel, then the verso.')
    rect(32,237,92,7,'#dedaca')
    rule(32,236,125,236,RECTO,2.6)
    rule(125,236,125,245,EDGE,2.6)
    rule(125,245,32,245,VERSO,2.6)
    text(32,233,'RECTO OUT',8,RED)
    text(32,251,'VERSO OUT',8)
    text(70,242,'CORE',8)
    text(130,242,'FORE-EDGE OUT',8)
    text(16,270,'Stack recto up with HEAD on the left. Leaf 001 is uppermost.')
    text(16,278,'The crops above are enlarged for recognition. Use the next page at 100% for a trial fold.',9,SLATE)
    c.showPage()

    heading('WORKSHOP   /   ONE SACRIFICIAL LEAF','Test the stock before the edition',
            'A4 portrait, 100%, single-sided. Check both gauges with a ruler before scoring.')
    rule(19,69,69,69);rule(19,67,19,71);rule(69,67,69,71)
    rule(172,59,172,79);rule(170,59,174,59);rule(170,79,174,79)
    text(19,64,'50 mm horizontal',10);text(129,69,'20 mm vertical',10)
    b,t,depth,length=spec['band_mm'],spec['stock_mm'],spec['depth_mm'],spec['length_mm']
    left,top=39,96
    y=top+depth
    bottom=y+t+depth
    for corner,sign in ((left,-1),(left+length,1)):
        for height,d in ((top,-1),(bottom,1)):
            rule(corner+sign*.7,height,corner+sign*2.6,height)
            rule(corner,height+d*.7,corner,height+d*2.6)
        rule(corner+sign*.35,y,corner+sign*4.4,y,RED,.42)
        rule(corner+sign*.35,y+t,corner+sign*2.8,y+t,RED,.42)
    for band_y,span,color in ((y-b,b,RECTO),(y,t,EDGE),(y+t,b,VERSO)):
        rect(left,band_y,length,span,color)
    text(left+3,top+6,'HEAD   /   RECTO',8)
    text(left+3,bottom-4,'HEAD   /   VERSO',8)
    text(left+3,top+18,'Bench sample   /   keep this leaf out of the artwork stack.',9,SLATE)
    text(16,204,'Inspect the fold',17,INK,'Times-Roman')
    text(16,215,'1. Score between the paired ticks, cut the net, then wrap it around your chosen core.')
    text(16,223,'2. In an edge-on view the middle teal band should occupy the whole fore-edge.')
    text(16,231,'3. Amber or navy on the edge indicates registration error. Check both ends for skew.')
    text(16,239,'4. Measure the finished leaf. Change core or paper stock and repeat if the fit is poor.')
    text(16,255,f"Target edge  {t:g} mm     /     Target face strip  {b:g} mm     /     Measured edge __________ mm")
    text(16,269,'Stock _________________________    Paper ____________________    Date ______________')
    text(16,280,'Digital workshop aid. Record your own physical measurements on this sheet.',9,SLATE)
    c.showPage()
