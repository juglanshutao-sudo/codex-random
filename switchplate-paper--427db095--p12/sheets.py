"""Full-size A4 proof, dimensions and plotting commands expressed in mm."""
from math import ceil
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4

TW, TH, OVERLAP = 182, 208, 10
INK, GUIDE, ALERT = '#16333b', '#65777b', '#ae382b'


def tile_grid(bounds):
    x0,y0,x1,y1 = bounds
    def count(extent, capacity):
        return max(1, 1+ceil((extent+6-capacity)/(capacity-OVERLAP)))
    grid = count(x1-x0,TW), count(y1-y0,TH)
    if grid[0]*grid[1] > 128:
        raise ValueError('drawing exceeds 128 A4 pages; check pitch and offsets')
    return grid


def write_pdf(path, keys, bad, bounds, grid, pitch, width, height):
    c = Canvas(str(path),pagesize=A4,invariant=True)
    c.setTitle('Switchplate / full-scale paper proof')
    W,H = A4
    def point(x,y):
        return x*mm, H-y*mm
    def line(x,y,X,Y,color=GUIDE,weight=.18):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight*mm)
        c.line(*point(x,y),*point(X,Y))
    def label(x,y,value,size=8,color=INK,font='Helvetica'):
        c.setFillColor(HexColor(color))
        c.setFont(font,size)
        c.drawString(*point(x,y),str(value))
    cols,rows = grid
    for row in range(rows):
        for col in range(cols):
            left = bounds[0]-3+col*(TW-OVERLAP)
            top = bounds[1]-3+row*(TH-OVERLAP)
            label(14,15,'SWITCHPLATE   /   DIMENSIONAL PROOF',9,font='Helvetica-Bold')
            label(14,28,'Switch positions',25,font='Helvetica-Bold')
            label(147,25,f'SHEET   {col+1},{row+1}   /   {cols} x {rows}',9)
            label(14,36,f'{len(keys)} switches    /    pitch {pitch:g} mm    /    aperture {width:g} x {height:g} mm')
            line(14,40,196,40)
            ox,oy = 14,47
            c.saveState()
            clip = c.beginPath()
            clip.rect(ox*mm,H-(oy+TH)*mm,TW*mm,TH*mm)
            c.clipPath(clip,stroke=0)
            for key in keys:
                pts = [(ox+x-left,oy+y-top) for x,y in key.corners]
                color = ALERT if key.id in bad else INK
                for i in range(4):
                    line(*pts[i-1],*pts[i],color,.25)
                x,y = ox+key.x-left,oy+key.y-top
                line(x-1.1,y,x+1.1,y,color)
                line(x,y-1.1,x,y+1.1,color)
                label(x-2.8,y+3.8,key.id,5.7,color)
            # Crosshairs share global coordinates on adjacent sheets.
            if cols*rows>1:
                for x in range(0,cols):
                    for y in range(0,rows):
                        gx = ox+(x-col)*(TW-OVERLAP)+OVERLAP/2
                        gy = oy+(y-row)*(TH-OVERLAP)+OVERLAP/2
                        for xx,yy in ((gx,gy),(gx,gy+TH-OVERLAP),(gx+TW-OVERLAP,gy)):
                            line(xx-2,yy,xx+2,yy,GUIDE,.13)
                            line(xx,yy-2,xx,yy+2,GUIDE,.13)
            c.restoreState()
            for x,y,dx,dy in [(ox,oy,-1,-1),(ox+TW,oy,1,-1),(ox,oy+TH,-1,1),(ox+TW,oy+TH,1,1)]:
                line(x,y,x+dx*2,y)
                line(x,y,x,y+dy*2)
            label(14,263,'CALIBRATION   /   50 mm',8,font='Helvetica-Bold')
            line(14,269,64,269,INK,.22)
            for i in range(6):
                line(14+10*i,267.5,14+10*i,270.5,INK,.22)
            label(81,264,'Print at 100% / Actual size. Check the 50 mm scale.')
            label(81,270,'Multi-sheet: overlay matching crosses (10 mm overlap).')
            label(14,283,'Switch apertures only. Stabilizers and plate edges excluded.',8)
            label(148,283,f'{len(bad)} flagged switches',8,ALERT if bad else INK)
            c.showPage()
    c.save()
