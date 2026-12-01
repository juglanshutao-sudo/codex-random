"""Draw a rehearsal score at a uniform time scale, with two systems per scene."""
import math
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

INK = "#132F32"
MUTED = "#435A59"
LINES = "#BAC8BF"
ACCENTS = {"keel": "#235A63", "rail": "#9C4E38", "lamp": "#597345"}


def print_score(album, events, path):
    c = Canvas(str(path), pagesize=(864, 576), invariant=True, pageCompression=1)
    c.setTitle(album["title"] + " | rehearsal plates")
    c.setAuthor("Glass Harbor")
    for index, scene in enumerate(album["scenes"], 1):
        c.setFillColor(HexColor("#F6F3E9"))
        c.rect(0, 0, 864, 576, fill=1, stroke=0)
        c.setFillColor(HexColor(INK))
        c.setFont("Helvetica", 10)
        c.drawString(38, 542, album["title"].upper() + "   /   A TRIO FOR FRICTION GLASS")
        c.drawRightString(826, 542, f"REHEARSAL PLATE    {index:02d} / {len(album['scenes']):02d}")
        c.setLineWidth(.7)
        c.setStrokeColor(HexColor(INK))
        c.line(38, 530, 826, 530)
        c.setFont("Times-Roman", 41)
        c.drawString(38, 482, scene["title"])
        c.setFont("Times-Italic", 13)
        c.drawString(40, 458, scene["cue"])
        c.setFillColor(HexColor(MUTED))
        c.setFont("Helvetica", 9)
        c.drawRightString(826, 485, f"{scene['seconds']:g} SEC     /     THREE PARTS")
        half = scene["seconds"] / 2
        left, right = 101, 826
        selected = [e for e in events if e["scene"] == scene["id"]]
        for system, top in enumerate((406, 237)):
            a, b = system * half, (system + 1) * half
            def xpos(time):
                return left + (right-left) * (time-a) / half
            ticks = [a] + [float(i) for i in range(math.floor(a)+1, math.ceil(b)) if i % 2 == 0 and i-a >= .75 and b-i >= .75] + [b]
            c.setFont("Helvetica", 8)
            for tick in ticks:
                x = xpos(tick)
                c.setFillColor(HexColor(MUTED))
                c.drawCentredString(x, top + 10, f"{tick:g}s")
                c.setStrokeColor(HexColor(LINES))
                c.setDash(1, 2)
                c.setLineWidth(.42)
                c.line(x, top + 3, x, top - 110)
            c.setDash()
            for i, voice in enumerate(("lamp", "rail", "keel")):
                y = top - 19 - i * 36
                c.setLineWidth(.45)
                c.setStrokeColor(HexColor(LINES))
                c.line(left, y, right, y)
                c.setFillColor(HexColor(INK))
                c.setFont("Helvetica-Bold", 8)
                c.drawString(39, y - 3, voice.upper())
                for e in selected:
                    start, end = e["start_s"], e["start_s"] + e["hold_s"]
                    if e["voice"] != voice or start >= b or end <= a:
                        continue
                    x, x2 = xpos(max(start, a)), xpos(min(end, b))
                    c.setStrokeColor(HexColor(ACCENTS[voice]))
                    c.setLineWidth(1.5 + e["pressure"] * 3.4)
                    c.line(x, y, x2, y)
                    c.setFillColor(HexColor(ACCENTS[voice]))
                    if start >= a:
                        if e["gesture"] == "circle":
                            c.circle(x, y, 3.8, stroke=0, fill=1)
                        elif e["gesture"] == "catch":
                            c.rect(x - 3, y - 3.5, 6, 7, stroke=0, fill=1)
                        else:
                            c.setLineWidth(1.5)
                            c.line(x - 2, y - 4, x + 2, y + 4)
                    c.setFont("Helvetica", 8)
                    label = e["dry_note"] if start >= a else "(" + e["dry_note"] + ")"
                    c.drawString(min(x + 1, right - c.stringWidth(label, "Helvetica", 8)), y + 7, label)
        c.setStrokeColor(HexColor(INK))
        c.setLineWidth(.7)
        c.line(38, 92, 826, 92)
        c.setFillColor(HexColor(INK))
        c.setFont("Times-Italic", 12)
        c.drawString(39, 71, "Reading the parts")
        c.setFont("Helvetica", 9)
        c.drawString(140, 72, "Bar = contact time. Weight = pressure. Label = dry bowl pitch. Parentheses carry a stroke across the break.")
        c.drawString(140, 53, "Round = circle     /     Square = catch     /     Slash = brush. Water levels and sounding Hz appear in event-sheet.csv.")
        c.showPage()
    c.save()
