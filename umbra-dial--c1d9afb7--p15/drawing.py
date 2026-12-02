"""A tiny millimetre drawing surface with equivalent SVG and PDF backends."""
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

INK = "#172f35"
TEAL = "#126961"
RUST = "#9e482d"
LIGHT = "#d5e2da"
FAINT = "#f2f5ee"
WHITE = "#ffffff"

FONTS = {
    "body": ("LiberationSans-Regular", "Arial, sans-serif"),
    "bold": ("LiberationSans-Bold", "Arial, sans-serif"),
    "serif": ("LiberationSerif-Regular", "Georgia, serif"),
    "mono": ("LiberationMono-Regular", "monospace"),
}


@dataclass
class Sheet:
    w: float
    h: float
    items: list = field(default_factory=list)

    def path(self, points, ink=INK, width=.3, fill=None, closed=False, dash=None, tag=None):
        self.items.append(("path", list(points), ink, width, fill, closed, dash, tag))

    def line(self, x1, y1, x2, y2, **style):
        self.path([(x1,y1), (x2,y2)], **style)

    def text(self, x, y, value, size=3.5, face="body", ink=INK, anchor="start"):
        self.items.append(("text", x, y, str(value), size, face, ink, anchor))

    def svg(self, path):
        el = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                        width=f"{self.w}mm", height=f"{self.h}mm",
                        viewBox=f"0 0 {self.w} {self.h}")
        for item in self.items:
            if item[0] == "path":
                _, pts, ink, width, fill, closed, dash, tag = item
                attrs = {"points": " ".join(f"{x:.6f},{y:.6f}" for x,y in pts),
                         "fill":fill or "none", "stroke":ink or "none",
                         "stroke-width":str(width), "stroke-linejoin":"round"}
                if dash:
                    attrs["stroke-dasharray"] = " ".join(map(str, dash))
                if tag:
                    attrs["id"] = tag
                ET.SubElement(el, "polygon" if closed else "polyline", attrs)
            else:
                _, x, y, value, size, face, ink, anchor = item
                ET.SubElement(el,"text", {"x":str(x),"y":str(y),"fill":ink,
                    "font-family":FONTS[face][1],"font-size":str(size),
                    "font-weight":"bold" if face=="bold" else "normal",
                    "text-anchor":anchor}).text = value
        ET.indent(el)
        ET.ElementTree(el).write(path, encoding="utf-8", xml_declaration=True)


def save_pdf(sheets, path):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for name, _ in FONTS.values():
        pdfmetrics.registerFont(TTFont(name, str(Path(__file__).with_name("fonts") / (name + ".ttf"))))
    canvas = Canvas(str(path), invariant=1, pageCompression=1)
    canvas.setTitle("Umbra Dial | Horizontal sundial field plates")
    canvas.setAuthor("Umbra Dial")
    for s in sheets:
        canvas.setPageSize((s.w*mm,s.h*mm))
        for item in s.items:
            if item[0] == "path":
                _, pts, ink, width, fill, closed, dash, _ = item
                p = canvas.beginPath()
                p.moveTo(pts[0][0]*mm,(s.h-pts[0][1])*mm)
                for x,y in pts[1:]:
                    p.lineTo(x*mm,(s.h-y)*mm)
                if closed:
                    p.close()
                if fill:
                    canvas.setFillColor(HexColor(fill))
                if ink:
                    canvas.setStrokeColor(HexColor(ink))
                canvas.setLineWidth(width*mm)
                canvas.setLineJoin(1)
                canvas.setDash([n*mm for n in dash] if dash else [])
                canvas.drawPath(p, stroke=int(bool(ink)), fill=int(bool(fill)))
            else:
                _, x,y,value,size,face,ink,anchor = item
                canvas.setFillColor(HexColor(ink))
                canvas.setFont(FONTS[face][0], size*mm)
                method = {"start":canvas.drawString,"middle":canvas.drawCentredString,
                          "end":canvas.drawRightString}[anchor]
                method(x*mm,(s.h-y)*mm,value)
        canvas.showPage()
    canvas.save()
