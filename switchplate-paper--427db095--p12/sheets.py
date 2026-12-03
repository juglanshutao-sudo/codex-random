"""Full-size A4 proof, dimensions and plotting commands expressed in mm."""
from math import ceil
from geometry import classify, EPS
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


def sheet_plan(keys, bad, bounds, grid):
    """Locate complete and clipped aperture polygons on each A4 sheet."""
    columns, rows = grid
    sheets = []
    for row in range(rows):
        for col in range(columns):
            x = bounds[0] - 3 + col*(TW-OVERLAP)
            y = bounds[1] - 3 + row*(TH-OVERLAP)
            right, bottom = x+TW, y+TH
            frame = [(x,y),(right,y),(right,bottom),(x,bottom)]
            full, clipped = [], []
            for key in keys:
                if all(x-EPS <= a <= right+EPS and y-EPS <= b <= bottom+EPS for a,b in key.corners):
                    full.append(key.id)
                elif classify(key.corners,frame) == 'overlap':
                    clipped.append(key.id)
            sheets.append(dict(page=len(sheets)+1, column=col+1, row=row+1,
                               bounds_mm=[x,y,right,bottom], full=full, clipped=clipped,
                               flagged=sorted(bad.intersection(full+clipped))))
    return sheets


def write_pdf(path, keys, bad, sheets, grid, pitch, width, height):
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
    for sheet in sheets:
        col, row = sheet['column']-1, sheet['row']-1
        left, top, _, _ = sheet['bounds_mm']
        visible_ids = set(sheet['full'] + sheet['clipped'])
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
            if key.id not in visible_ids:
                continue
            pts = [(ox+x-left,oy+y-top) for x,y in key.corners]
            color = ALERT if key.id in bad else INK
            for i in range(4):
                line(*pts[i-1],*pts[i],color,.25)
            x,y = ox+key.x-left,oy+key.y-top
            line(x-1.1,y,x+1.1,y,color)
            line(x,y-1.1,x,y+1.1,color)
            label(x-2.8,y+3.8,key.id,5.7,color)
        # Each adjacent tile shares the two corner marks on its overlapping edge.
        if cols*rows > 1:
            for x in (ox+OVERLAP/2, ox+TW-OVERLAP/2):
                for y in (oy+OVERLAP/2, oy+TH-OVERLAP/2):
                    line(x-2,y,x+2,y,GUIDE,.13)
                    line(x,y-2,x,y+2,GUIDE,.13)
        c.restoreState()
        for x,y,dx,dy in [(ox,oy,-1,-1),(ox+TW,oy,1,-1),(ox,oy+TH,-1,1),(ox+TW,oy+TH,1,1)]:
            line(x,y,x+dx*2,y)
            line(x,y,x,y+dy*2)
        label(14,263,'CALIBRATION   /   50 mm',8,font='Helvetica-Bold')
        line(14,269,64,269,INK,.22)
        for i in range(6):
            line(14+10*i,267.5,14+10*i,270.5,INK,.22)
        label(81,264,'Print at 100% / Actual size. Check the 50 mm scale.')
        if cols*rows > 1:
            label(81,270,'Overlay matching crosses (10 mm overlap).')
            label(14,277,f"Apertures crossing sheet boundary: {len(sheet['clipped'])}. IDs in report.json.",8)
        label(14,283,'Switch apertures only. Stabilizers and plate edges excluded.',8)
        label(130,283,f"Flagged: {len(sheet['flagged'])} on sheet / {len(bad)} total",8,
              ALERT if sheet['flagged'] else INK)
        c.showPage()
    c.save()
