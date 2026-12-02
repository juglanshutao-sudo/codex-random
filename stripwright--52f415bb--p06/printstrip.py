"""Millimetre strip geometry with full-size SVG, tiled A4 PDF and setup coupon."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib.units import mm
from score import PITCHES, ScoreError

LEAD = 16000
TAIL = 14000
SLOT = 190000
NS = "http://www.w3.org/2000/svg"


def attr(um):
    return f"{um/1000:.3f}".rstrip("0").rstrip(".") or "0"


def positions(rows, g, reverse):
    points = []
    for r in rows:
        if r["final_tick"] is None:
            continue
        y = g["low_edge_mm"] + PITCHES.index(r["pitch"]) * g["row_pitch_mm"]
        if reverse:
            y = g["width_mm"] - y
        points.append(dict(id=r["id"], pitch=r["pitch"], x=LEAD + r["final_tick"]*g["tick_mm"], y=y))
    return sorted(points, key=lambda p: (p["x"],p["y"],p["id"]))


def segments(points, radius):
    """Prefer the last permitted cut. A hole has 1 mm of intact paper before a seam."""
    length = max([p["x"] for p in points], default=LEAD) + TAIL
    columns = sorted({p["x"] for p in points})
    cuts = [0]
    while length-cuts[-1] > SLOT:
        x = cuts[-1]+SLOT
        for cx in reversed(columns):
            if cx - radius - 1000 > x:
                continue
            if cx + radius + 1000 <= x:
                break
            x = cx - radius - 1000
        if x <= cuts[-1] + 5000:
            raise ScoreError("no clear vertical splice fits A4; increase tick_mm or reduce the dense passage")
        cuts.append(x)
    return list(zip(cuts, cuts[1:] + [length]))


def long_svg(target, width, length, hole_diam, points):
    ET.register_namespace("", NS)
    s = ET.Element(f"{{{NS}}}svg", width=attr(length)+"mm", height=attr(width)+"mm",
                   viewBox=f"0 0 {attr(length)} {attr(width)}", version="1.1")
    ET.SubElement(s, "title").text = "Stripwright | feed left end first | print at 100%"
    ET.SubElement(s, "rect", x="0",y="0",width=attr(length),height=attr(width),
                  fill="white",stroke="#222",attrib={"stroke-width":"0.18"})
    ET.SubElement(s, "path", d="M 9 5 H 4 L 6 3 M 4 5 L 6 7", fill="none",stroke="#222",attrib={"stroke-width":"0.35"})
    for p in points:
        ET.SubElement(s, "circle", id=p["id"], cx=attr(p["x"]), cy=attr(p["y"]),r=attr(hole_diam/2),
                      fill="none",stroke="#141414",attrib={"data-pitch":p["pitch"],"stroke-width":"0.2"})
    ET.ElementTree(s).write(target, encoding="utf-8", xml_declaration=True)


def pdf_canvas(path):
    return Canvas(str(path), pagesize=(210*mm,297*mm), invariant=1, pageCompression=1)


def label(c, x, y, text, size=9):
    c.setFont("Helvetica",size)
    c.drawString(x*mm,(297-y)*mm,text)


def rect(c, x, y, w, h):
    c.rect(x*mm, (297-y-h)*mm, w*mm, h*mm)


def hole(c, x, y, radius):
    c.circle(x*mm,(297-y)*mm,radius*mm,stroke=1,fill=0)


def rule(c, x, y, dx, dy):
    c.line(x*mm,(297-y)*mm,(x+dx)*mm,(297-y-dy)*mm)


def scale(c):
    label(c,10,277,"Measure this line before punching. Print at actual size / 100%.")
    rule(c,10,283,50,0)
    for x in (10,60):
        rule(c,x,281,0,4)
    label(c,64,284,"50 mm")


def edition_label(canvas, title, edition, window, y):
    face = "STSong-Light"
    pdfmetrics.registerFont(UnicodeCIDFont(face))
    text = " ".join(title.split())[:120]
    while text and pdfmetrics.stringWidth(text, face, 10) > 126*mm:
        text = text[:-1]
    canvas.setFont(face,10)
    canvas.drawString(10*mm,(297-y)*mm,text)
    canvas.setFont("Helvetica",8)
    canvas.drawRightString(199*mm,(297-y)*mm,f"Edition {edition} | window {window} ticks")


def calibration(out, g, reverse, title, edition, window):
    c = pdf_canvas(out/"calibration.pdf")
    c.setTitle("Stripwright | Calibration")
    label(c,10,18,"Stripwright / calibration coupon",16)
    label(c,10,27,"Cut the outlines. Feed the left end first. Punch all rings on original or compatible card stock.")
    edition_label(c,title,edition,window,34)
    width = g["width_mm"]/1000
    radius = g["hole_mm"]/2000
    low = g["low_edge_mm"]/1000
    step = g["row_pitch_mm"]/1000
    sign = -1 if reverse else 1
    start = width-low if reverse else low
    label(c,10,41,"Orientation: ascending C4, C5, C6. Correct the low-note edge if these run downward.")
    rect(c,10,45,150,width)
    for i in (0,7,14):
        hole(c,30+i*7,45+start+sign*i*step,radius)
    top = 58+width
    label(c,10,top,"Repeat test: punch each pair, turn steadily, record the smallest gap that reliably plays twice.")
    top += 5
    rect(c,10,top,190,width)
    # A compact sweep chosen around the user's current setting, printed beside each pair.
    center = g["gap_mm"]/1000
    gaps = sorted({round(max(2*radius, min(20,center*m)),3) for m in (0.6,0.8,1,1.2,1.4)})
    for i, gap in enumerate(gaps):
        x = 21+35*i
        y = top+start+sign*7*step
        hole(c,x,y,radius)
        hole(c,x+gap,y,radius)
        label(c,x-2,top+width+5,f"{gap:g} mm",8)
    label(c,10,top+width+14,"If the sweep is insufficient, use custom spaced notes on a test project; set machine.gap_mm.")
    scale(c)
    c.save()


def write_print(out, rows, g, reverse, title, window):
    identity=json.dumps([title,window,rows,g,reverse],sort_keys=True,ensure_ascii=False).encode()
    edition=hashlib.sha256(identity).hexdigest()[:10]
    pts = positions(rows,g,reverse)
    width = g["width_mm"]/1000
    radius = g["hole_mm"]/2000
    tiles = segments(pts, (g["hole_mm"]+1)//2)
    long_svg(out/"strip.svg",g["width_mm"],tiles[-1][1],g["hole_mm"],pts)
    c = pdf_canvas(out/"pages.pdf")
    c.setTitle("Stripwright | full-scale punch score")
    perpage = max(1, int(225//(width+19)))
    manifest = []
    for j,(begin,end) in enumerate(tiles):
        slot = j%perpage
        if slot == 0:
            if j:
                c.showPage()
            c.setLineWidth(0.2*mm)
            label(c,10,15,"Stripwright / punch score",16)
            label(c,10,23,"Cut each outlined strip. Match numbered ends in sequence and butt-join with tape on the back.")
            edition_label(c,title,edition,window,30)
            scale(c)
        y = 42 + slot*(width+19)
        label(c,10,y-4, f"STRIP {j+1:02d} / {len(tiles):02d}    start {attr(begin)} mm    end {attr(end)} mm    |    FEED LEFT END FIRST",8)
        rect(c,10,y,(end-begin)/1000,width)
        ids = []
        for p in pts:
            if begin <= p["x"] < end:
                hole(c,10+(p["x"]-begin)/1000,y+p["y"]/1000,radius)
                ids.append(p["id"])
        manifest.append(dict(segment=j+1, page=j//perpage+1, start_um=begin, end_um=end,
                             page_origin_mm=[10,y],note_ids=ids))
    c.save()
    calibration(out,g,reverse,title,edition,window)
    (out/"layout.json").write_text(json.dumps(dict(title=title,edition=edition,window_cap=window,unit="micrometre", strip_width_um=g["width_mm"],
        radius_um=g["hole_mm"]/2, holes=pts, segments=manifest), indent=2)+"\n",encoding="utf-8")
