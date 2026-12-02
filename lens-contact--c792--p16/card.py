"""Generate a field card with a calibrated 1:1 movement ruler."""
import math
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path

import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from optics import UNITS, focus_window

INK, MUTED, ACCENT, RULE = "#202E32", "#4C6268", "#9C3B24", "#C1CBCD"
PAGE_W, PAGE_H = 210, 148


def amount(value, unit):
    if math.isinf(value):
        return "INF"
    return f"{value / UNITS[unit]:.4g}"


def directed(value, unit, upward):
    if math.isinf(value):
        return "INF"
    v = Decimal.from_float(value / UNITS[unit])
    quantum = Decimal(1).scaleb(v.adjusted()-3)
    rounded = v.quantize(quantum, rounding=ROUND_CEILING if upward else ROUND_FLOOR)
    return f"{float(rounded):.4g}"


class Page:
    def __init__(self, output):
        font_dir = Path(reportlab.__file__).parent / "fonts"
        for name, file in [("Vera", "Vera.ttf"), ("VeraBold", "VeraBd.ttf")]:
            pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
        self.c = canvas.Canvas(output, pagesize=(PAGE_W*mm, PAGE_H*mm), invariant=1)
        self.c.setTitle("Lens Contact | Focus field card")
        self.c.setAuthor("Lens Contact")
        self.c.setSubject("Print-conditioned geometric focus intervals and 1:1 extension scale")

    def text(self, x, y, content, size=9, font="Vera", color=INK, align="left"):
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        paint = {"left": self.c.drawString, "center": self.c.drawCentredString,
                 "right": self.c.drawRightString}[align]
        paint(x*mm, (PAGE_H-y)*mm, content)

    def line(self, x, y, endx, endy, width=0.25, color=RULE):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(width*mm)
        self.c.line(x*mm, (PAGE_H-y)*mm, endx*mm, (PAGE_H-endy)*mm)

    def box(self, x, y, w, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x*mm, (PAGE_H-y-h)*mm, w*mm, h*mm, fill=1, stroke=0)


def draw_ruler(p, setup):
    x, y = 10, 128
    p.text(x, 117, "Bellows travel from infinity", 11, "VeraBold")
    p.line(x, y, x+50, y, .23, INK)
    for tick in range(51):
        depth = 4 if tick % 10 == 0 else 2.5 if tick % 5 == 0 else 1.4
        p.line(x+tick, y, x+tick, y-depth, .18, INK)
        if tick % 10 == 0:
            p.text(x+tick, y+3.7, str(tick), 7, color=MUTED, align="center")
    if setup.extension <= 50:
        pos = x + setup.extension
        p.line(pos, y-5, pos, y-1, .55, ACCENT)
        p.line(pos-.85, y-5, pos+.85, y-5, .6, ACCENT)
    p.text(x, 138, f"Focus travel   {setup.extension:.4g} mm", 9, "VeraBold", ACCENT)
    p.text(78, 118, "Using the card", 11, "VeraBold")
    p.text(78, 124, "Set the focus distance. Use the first stop covering your scene.", 9)
    p.text(78, 129, "With unit focusing, extend the lens from infinity by the travel shown.", 9)
    p.text(78, 134, "Print at actual size. Check the ruler endpoints measure 50 mm.", 9)
    p.text(78, 139, "Actual sharpness also depends on lens design, motion and diffraction.", 8, color=MUTED)


def draw_card(output, setup, rows):
    p = Page(output)
    u = setup.unit
    d = lambda v: amount(v, u)
    selected = next((r for r in rows if r.covers), None)
    p.box(0, 0, 210, 2, ACCENT)
    p.text(10, 11, "LENS CONTACT   /   FIELD OPTICS", 8, "VeraBold", ACCENT)
    p.text(10, 23, f"{setup.f:g} mm focus card", 24, "VeraBold")
    p.text(200, 11, "WIDEST COVERING STOP", 8, "VeraBold", MUTED, "right")
    p.text(200, 23, f"f/{selected.stop:g}" if selected else "None", 23, "VeraBold", INK, "right")
    p.line(10, 28, 200, 28, .4, INK)
    focus_label = "Calculated focus" if setup.automatic else "Focus"
    p.text(10, 35, f"{focus_label}  {d(setup.focus)} {u}      Subject  {d(setup.near)} to {d(setup.far)} {u}", 12, "VeraBold")
    p.text(10, 41, f"Captured width {setup.capture:g} mm   /   Print width {setup.print_width:g} mm   /   View {setup.viewing:g} mm", 9)
    p.text(10, 46, f"Angular blur diameter {setup.acuity:g} arcmin   /   Acceptable sensor blur diameter {setup.coc*1000:.4g} microns", 9)
    if selected:
        low, high = focus_window(setup, selected.stop)
        low_label, high_label = directed(low,u,True), directed(high,u,False)
        window = f"Set between {low_label} and {high_label} {u} at f/{selected.stop:g}."
        if float(low_label) > float(high_label):
            window = f"Narrow focus window at f/{selected.stop:g}. Consult the full-precision JSON limits."
        p.text(10, 51, window, 8, color=MUTED)
    p.text(10, 56, f"Focus limits  /  {u}", 11, "VeraBold")
    p.text(108, 56, f"Distance bands  /  reciprocal scale ({u})", 11, "VeraBold")
    for x, title in [(10,"Stop"),(31,"Near"),(54,"Far"),(79,"Hyperfocal")]:
        p.text(x, 61, title, 8, "VeraBold", MUTED)
    x0, x1 = 108, 199
    anchor = .9 * min(setup.near, *(r.near for r in rows))

    def at(distance):
        return x1 - (x1-x0) * (anchor/distance)

    row_spacing = 4.9
    for k in range(5):
        t = k / 4
        val = math.inf if k == 4 else anchor/(1-t)
        pos = x0 + (x1-x0)*t
        p.text(pos, 61, d(val), 7, color=MUTED, align="center")
        p.line(pos, 62, pos, 63+len(rows)*row_spacing, .14)
    for i, r in enumerate(rows):
        y = 67+i*row_spacing
        color = ACCENT if r is selected else INK
        font = "VeraBold" if r is selected else "Vera"
        for x, val in [(10,f"f/{r.stop:g}"),(31,d(r.near)),(54,d(r.far)),(79,directed(r.hyperfocal,u,True))]:
            p.text(x, y, val, 9, font, color)
        a, b = at(r.near), at(r.far)
        p.line(a, y-1, b, y-1, .8, color)
        for xpos in [a,b]:
            p.line(xpos, y-2.25, xpos, y+.25, .4, color)
        for xpos in [at(setup.near),at(setup.far)]:
            p.box(xpos-.35, y-2.5, .7, 3, "#657D80")
    p.text(108, 67+len(rows)*row_spacing, "Bars show focus limits. Vertical ticks mark subject bounds.", 7, color=MUTED)
    p.line(10, 111, 200, 111, .4, INK)
    draw_ruler(p, setup)
    p.c.showPage()
    p.c.save()
