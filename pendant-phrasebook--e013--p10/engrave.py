"""Engrave each bar as a paper strip on an A4 page."""
from pathlib import Path
import reportlab
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

from model import name

INK = HexColor("#1a3541")
MUTED = HexColor("#4f6167")
RUST = HexColor("#94492d")
RULE = HexColor("#a8b2af")
WASH = HexColor("#f0f2ee")
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
# ReportLab distributes the embeddable Bitstream Vera fonts with its wheel.
for face, filename in [("Vera", "Vera.ttf"), ("Vera-Bold", "VeraBd.ttf"),
                       ("Vera-Italic", "VeraIt.ttf")]:
    pdfmetrics.registerFont(TTFont(face, str(Path(reportlab.__file__).parent / "fonts" / filename)))


def label(c, x, y, value, size=10, font="Vera", color=INK, max_width=None):
    if not value.isascii():
        font = "STSong-Light"
    if max_width:
        width = pdfmetrics.stringWidth(value, font, size)
        size = min(size, size * max_width / max(width, 1))
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawString(x, y, value)


def line(c, x1, y1, x2, y2, color=RULE, width=0.6):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x1, y1, x2, y2)


def hole(c, x, y, state, radius=4.3):
    c.setStrokeColor(INK)
    c.setLineWidth(1.1)
    c.setFillColor(INK if state == "x" else white)
    c.circle(x, y, radius, stroke=1, fill=1)
    if state == "h":
        c.setFillColor(INK)
        c.wedge(x-radius, y-radius, x+radius, y+radius, -90, 180, stroke=0, fill=1)


def grip(c, x, y, states):
    for dx, dy, state in zip((-7, 7, -7, 7), (6, 6, -6, -6), states):
        hole(c, x + dx, y + dy, state)


def bar(c, top, number, events, chart, shift, meter, masked):
    left, right = 86, A4[0]-38
    full_width = right-left
    unit = full_width / (meter * 2)
    label(c, 38, top-22, f"{number:02d}", 25, "Vera-Bold")
    label(c, 39, top-38, "BAR", 8, "Vera-Bold", MUTED)
    c.setFillColor(WASH)
    c.rect(left, top-21, full_width, 19, stroke=0, fill=1)
    for beat in range(meter):
        x = left + (beat*2)*unit
        label(c, x+5, top-15, str(beat+1), 10, "Vera-Bold")
        label(c, x+unit+5, top-15, "+", 9, color=MUTED)
        line(c, x, top-21, x, top-94, width=0.9)
    line(c, right, top-21, right, top-94)
    start = (number-1)*meter*2
    for ev in events:
        x = left + (ev.start-start)*unit
        extent = ev.length*unit
        cx = x + extent/2
        if ev.pitch is None:
            line(c, cx-6, top-50, cx+6, top-50, MUTED, 2.2)
            label(c, cx-11, top-76, "REST", 8, "Vera-Bold", MUTED)
        else:
            target = ev.pitch+shift
            grip(c, cx, top-50, chart[target])
            if ev.held:
                label(c, x+3, top-33, "TIE IN", 8, "Vera-Bold", RUST)
            if masked:
                line(c, cx-9, top-76, cx+9, top-76, MUTED)
            else:
                pitch = name(target)
                label(c, cx-pdfmetrics.stringWidth(pitch, "Vera-Bold", 10)/2,
                      top-76, pitch, 10, "Vera-Bold")
        line(c, x+2, top-86, x+extent-2, top-86, MUTED, 1.4)
        line(c, x+2, top-89, x+2, top-83, MUTED)
        line(c, x+extent-2, top-89, x+extent-2, top-83, MUTED)
    c.saveState()
    c.setDash(2, 3)
    line(c, 38, top-103, right, top-103)
    c.restoreState()


def cards(path, score, events, chart, shift, masked):
    c = Canvas(str(path), pagesize=A4, invariant=1)
    title = score["title"].strip()
    subtitle = "Write the note names." if masked else "Play each bar, then name its notes."
    edition = "STUDENT  /  RECALL" if masked else "TEACHER  /  KEY"
    c.setTitle(f"{title} | {edition}")
    c.setAuthor("Pendant Phrasebook")
    count = len(score["bars"])
    pages = (count+3)//4
    meter = score["beats_per_bar"]
    for page in range(pages):
        label(c, 38, 798, "PENDANT PHRASEBOOK", 10, "Vera-Bold", RUST)
        label(c, 410, 798, edition, 10, "Vera-Bold")
        line(c, 38, 785, A4[0]-38, 785, INK, 1.7)
        label(c, 38, 731, title, 48, "Vera-Bold", max_width=520)
        label(c, 40, 702, subtitle, 16, "Vera-Italic")
        label(c, 40, 678, score["instrument"], 10, "Vera-Bold", max_width=230)
        label(c, 286, 678, f"{meter}/4     |     {score['tempo']} BPM     |     {shift:+d} semitones", 10)
        line(c, 38, 664, A4[0]-38, 664)
        for i in range(page*4, min(page*4+4, count)):
            start, stop = i*meter*2, (i+1)*meter*2
            notes = [ev for ev in events if start <= ev.start < stop]
            bar(c, 649-(i % 4)*118, i+1, notes, chart, shift, meter, masked)
        line(c, 38, 167, A4[0]-38, 167, INK)
        label(c, 38, 148, "HOLE KEY", 9, "Vera-Bold", RUST)
        for x, state, meaning in [(45,"x","closed"),(124,"h","half"),(190,"o","open")]:
            hole(c, x, 129, state)
            label(c, x+12, 125, meaning, 10)
        label(c, 38, 100, "Top row: left / right middle fingers.", 10)
        label(c, 38, 84, "Bottom row: left / right index fingers.", 10)
        label(c, 300, 148, "COUNT & BREATH", 9, "Vera-Bold", RUST)
        label(c, 300, 125, "1 + 2 + ... counts equal eighth notes.", 10)
        label(c, 300, 100, "TIE IN: keep blowing from the previous note.", 10)
        label(c, 300, 84, "REST: silence for the marked duration.", 10)
        line(c, 38, 60, A4[0]-38, 60)
        label(c, 38, 42, "FOUR-HOLE PRACTICE SERIES", 8, "Vera-Bold", MUTED)
        label(c, 490, 42, f"{page+1:02d}   /   {pages:02d}", 9)
        c.showPage()
    c.save()
