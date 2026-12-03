"""Offline vector output using ReportLab. All drawing geometry is in top-down mm."""
import math
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from registration import W, H, CW, CH, TARGETS, compensate, reflect, back_slot, slot_origin

BLACK, MUTED, ORANGE, GREEN = "#1F302F", "#506663", "#AD4636", "#176B65"


def make_pdf(path, title):
    c = canvas.Canvas(str(path), pagesize=(W*mm, H*mm), invariant=1)
    c.setTitle(title)
    c.setAuthor("Duplex Proof")
    return c


def page(c):
    c.translate(0, H*mm)
    c.scale(mm, -mm)
    c.setLineJoin(1)
    c.setLineCap(1)


def ink(c, color):
    c.setFillColor(HexColor(color))
    c.setStrokeColor(HexColor(color))


def label(c, x, y, value, size=3, font="Helvetica", color=BLACK):
    c.saveState()
    c.translate(x, y)
    c.scale(1, -1)
    c.setFont(font, size)
    ink(c, color)
    c.drawString(0, 0, value)
    c.restoreState()


def poly(c, points, close=False, fill=False):
    p = c.beginPath()
    p.moveTo(*points[0])
    for pt in points[1:]:
        p.lineTo(*pt)
    if close:
        p.close()
    c.drawPath(p, stroke=1, fill=fill)


def sheet_header(c, left, right):
    label(c, 10, 10, left, 3.4, "Helvetica-Bold")
    label(c, 148, 10, right, 2.6, "Courier")
    ink(c, MUTED)
    c.setLineWidth(.18)
    c.line(10, 13, 200, 13)


def target(c, tag, x, y, back):
    number = "ABCD".index(tag)+1
    ink(c, ORANGE if back else GREEN)
    c.setLineWidth(.18)
    if back:
        c.circle(x, y, .46, fill=1)
        c.circle(x, y, 1.6)
    else:
        for sign in [-1,1]:
            c.line(x, y, x+sign*6, y)
            c.line(x, y, x, y+sign*6)
        for n in range(-5,6):
            if n:
                tick = 1.1 if n % 5 == 0 else .55
                c.line(x+n, y-tick, x+n, y+tick)
                c.line(x-tick, y+n, x+tick, y+n)
    # Concentric outlines distinguish matching corners when viewed through the sheet.
    for i in range(number):
        c.circle(x, y, 7+.6*i)
    if not back:
        label(c, x-1.3, y+13, tag, 3.6, "Helvetica-Bold", GREEN)


def calibration(path, edge, transform=None):
    c = make_pdf(path, "Four-corner duplex registration")
    for back in (False, True):
        page(c)
        if back and transform is not None:
            matrix(c, edge, transform)
        for tag, pt in TARGETS.items():
            p = reflect(pt, edge) if back else pt
            target(c, tag, *p, back)
        if not back:
            label(c, 32, 61, "DUPLEX PROOF    /    "+("VERIFY CORRECTION" if transform is not None else "CALIBRATION 01"), 3.6, "Courier", GREEN)
            label(c, 32, 80, "Read through the sheet", 9.2, "Times-Bold")
            lines = [
                "1   Print both pages on one A4 sheet, portrait, actual size (100%).",
                f"2   Select {edge}-edge duplex. Hold this FRONT toward you against light.",
                "3   Match ring counts at A-D. A mismatch means the flip is wrong.",
                "4   Read back dot minus front cross. Each short tick is 1 mm.",
                "5   Right is +x, down is +y. Enter each signed pair in the JSON.",
            ]
            for i, line in enumerate(lines):
                label(c, 32, 96+i*7, line, 3.5)
            ink(c, BLACK)
            c.setLineWidth(.3)
            c.line(32,149,132,149)
            c.line(32,147,32,151)
            c.line(132,147,132,151)
            label(c, 32, 156, "100 mm scale check", 3, "Courier")
            label(c, 32, 175, "Target         dx (mm)            dy (mm)", 3.8, "Courier-Bold")
            for i, tag in enumerate(TARGETS):
                y = 187+10*i
                label(c,34,y,tag, 3.6, "Courier")
                c.line(62,y,93,y)
                c.line(113,y,144,y)
            label(c, 32, 241, "Keep paper, tray and driver settings with the readings.", 3.4, "Helvetica-Oblique")
        else:
            label(c, 62, 141, "BACK   /   REGISTRATION DOTS", 4.2, "Courier-Bold", ORANGE)
            label(c, 62, 148, "View the four corners from the front.", 3.2)
        c.showPage()
    c.save()


def contour(c, i, back, color):
    """Original closed depth isolines; unique phase, lobes and station per motif."""
    ink(c, color)
    c.setLineWidth(.32 if not back else .23)
    for n in range(1, 10):
        pts = []
        for j in range(121):
            a = 2*math.pi*j/120
            r = (.16+n*.083)*(1+.13*math.sin((3+i%3)*a+i*.74)
                                +.09*math.cos(2*a-.35*i)+.05*math.sin(7*a))
            x = 31 + r*(23 if back else 22)*math.cos(a) + math.sin(i)*2
            y = 36 + r*(20 if back else 19)*math.sin(a)
            pts.append((x,y))
        poly(c, pts, True)
    x,y = 31 + 3*math.sin(i), 35 + 2*math.cos(i)
    ink(c, BLACK)
    c.setLineWidth(.45)
    c.line(x-1.5,y,x+1.5,y)
    c.line(x,y-1.5,x,y+1.5)


def cuts(c, x, y):
    ink(c, MUTED)
    c.setLineWidth(.16)
    for u, sx in ((x,-1),(x+CW,1)):
        for v, sy in ((y,-1),(y+CH,1)):
            c.line(u+sx*.35,v,u+sx*1.35,v)
            c.line(u,v+sy*.35,u,v+sy*1.35)


def draw_card(c, card, position, back):
    x,y = slot_origin(position)
    if not back:
        cuts(c, x, y)
    c.saveState()
    c.translate(x,y)
    art = card.get("back_image" if back else "front_image")
    if art is not None:
        width,height=art.getSize()
        scale=min(CW/width,CH/height)
        w,h=width*scale,height*scale
        c.translate((CW-w)/2,(CH+h)/2)
        c.scale(1,-1)
        c.drawImage(art,0,0,w,h,mask="auto")
        c.restoreState()
        return
    ink(c, card["ink"])
    c.setLineWidth(.23)
    c.rect(1.1,1.1,CW-2.2,CH-2.2)
    c.rect(3.4,3.5,1.2,4, fill=1)
    label(c, 6, 6.6, ("RETURN" if back else "STATION")+"  /  "+card["id"], 2.8, "Courier-Bold")
    ink(c, card["ink"])
    c.line(4,9,CW-4,9)
    contour(c, card["motif"], back, card["ink"])
    ink(c, card["ink"])
    c.line(4,63,CW-4,63)
    label(c, 4, 70.5, card["back"] if back else card["front"], 5.2, "Times-Bold")
    label(c, 4, 77, "SOUNDING ARCHIVE   /   "+str(card["motif"]).zfill(2), 2.35, "Courier", MUTED)
    c.restoreState()


def matrix(c, edge, transform):
    origin, ex, ey = [compensate(p, edge, transform) for p in [(0,0),(1,0),(0,1)]]
    x,y = origin
    c.transform(ex[0]-x, ex[1]-y, ey[0]-x, ey[1]-y, x,y)


def deck_pdf(path, title, sheets, edge, transform):
    c = make_pdf(path, title)
    for i, cards in enumerate(sheets, 1):
        for back in (False, True):
            page(c)
            sheet_header(c, title, f"{i:02d}  /  {'BACK ' if back else 'FRONT'}  /  {edge.upper()} EDGE")
            if back:
                matrix(c, edge, transform)
            for j,card in enumerate(cards):
                if card:
                    draw_card(c, card, back_slot(j,edge) if back else j, back)
            c.showPage()
    c.save()
