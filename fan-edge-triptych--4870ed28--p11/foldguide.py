"""One sheet to use at the assembly table; all sections are schematic."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from pressbench import workshop_pages

INK, ACCENT, GREY = '#294240','#a14b32','#637973'
FACE, EDGE, BACK = '#d59e68','#86aba1','#304c62'


def make_guide(directory,spec):
    c=Canvas(str(directory/'fold-guide.pdf'),pagesize=A4,invariant=1)
    c.setTitle('Tidal Station / Folding and viewing guide')
    w,h=A4
    def label(x,y,string,sz=10,ink=INK,font='Helvetica'):
        c.setFillColor(HexColor(ink));c.setFont(font,sz)
        c.drawString(x*mm,h-y*mm,string)
    def stroke(x1,y1,x2,y2,color,width=1):
        c.setStrokeColor(HexColor(color));c.setLineWidth(width)
        c.line(x1*mm,h-y1*mm,x2*mm,h-y2*mm)
    def block(x,y,ww,hh,color):
        c.setFillColor(HexColor(color));c.rect(x*mm,h-(y+hh)*mm,ww*mm,hh*mm,fill=1,stroke=0)
    label(16,17,'BOOK ARTS   /   ASSEMBLY SHEET',9,ACCENT)
    label(16,34,'The tidal station',33,INK,'Times-Roman')
    label(16,46,f"{spec['leaves']} numbered leaves     /     {spec['length_mm']} mm long     /     single-sided A4",11)
    stroke(16,53,194,53,INK,.5)
    label(16,67,'1. Score and trim',19,INK,'Times-Roman')
    label(16,76,'Print the plate at actual size. Check the 20 mm ruler. Score the two short ticks before trimming.')
    label(16,83,'Trim along the black corner marks. See leaf 001 enlarged on page 2. Test the stock with page 3.')
    for i,(name,color) in enumerate((('RECTO',FACE),('EDGE',EDGE),('VERSO',BACK))):
        block(24+i*56,93,51,5,color)
        label(24+i*56,106,name,9)
    label(16,120,'2. Wrap the edge',19,INK,'Times-Roman')
    label(16,129,'Place a rectangular core between the flaps. Attach the tails near the spine. Keep the edge free.')
    label(16,136,f"Trim and test the core so the wrapped leaf measures {spec['stock_mm']:g} mm. The shaded corners are exaggerated.")
    block(27,150,92,11,'#eee8db')
    stroke(27,149,120,149,FACE,3)
    stroke(120,149,120,162,EDGE,3)
    stroke(120,162,27,162,BACK,3)
    label(30,146,'RECTO UP',8,ACCENT)
    label(125,157,'printed fore-edge',10)
    label(16,180,'3. Stack and fan',19,INK,'Times-Roman')
    label(16,189,'Keep HEAD at the left; stack 001 uppermost, final leaf at the bottom. Grip the spine loosely.')
    label(16,196,'In the section views below the spine is on the left. Sight along the exposed colour bands.')
    for cidx,(direction,title) in enumerate(((1,'FORWARD'),(0,'CLOSED'),(-1,'BACK'))):
        x=21+62*cidx
        for i in range(5):
            shift=direction*(i-2)*2.1
            xy=x+5+shift
            yy=209+3*i
            block(xy,yy,34,2.9,'#e8e2d6')
            stroke(xy+34,yy,xy+34,yy+2.8,EDGE,1.2)
            stroke(xy+28,yy,xy+34,yy,FACE,1.2)
            stroke(xy+28,yy+2.8,xy+34,yy+2.8,BACK,1.2)
        label(x,233,title,9,ACCENT)
    label(16,246,f"For a full fan, expose {spec['band_mm']:g} mm per leaf. The last edge travels {(spec['leaves']-1)*spec['band_mm']:g} mm relative to the first.")
    label(16,253,'Sight from above for the forward fan, from below for the back fan. Keep HEAD on the left.')
    label(16,260,'The closed edge carries the boat. The front faces reveal mudflats; the reverse faces reveal night.')
    stroke(16,273,194,273,INK,.5)
    label(16,281,'This edition has been reconstructed digitally. Print fit and physical registration require a workshop proof.',9,GREY)
    c.showPage()
    workshop_pages(c,directory,spec)
    c.save()
