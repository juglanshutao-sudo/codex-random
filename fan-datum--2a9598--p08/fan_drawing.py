"""One physical-coordinate drawing rendered as a continuous SVG and registered A4 tiles."""
from dataclasses import dataclass
from math import ceil
from xml.etree import ElementTree as ET

from fan_geometry import division

INK = "#253a37"
STRING = "#7a8b85"
ACCENT = "#934325"
REFERENCE = "#48685c"
PAPER_WIDTH = 210
MAX_TILE_HEIGHT = 248
OVERLAP = 20
BODY_TOP = 34


@dataclass(frozen=True)
class Line:
    id: str
    a: tuple
    b: tuple
    colour: str
    width: float
    dash: tuple = ()


@dataclass(frozen=True)
class Label:
    id: str
    point: tuple
    value: str
    size: float = 2.8
    colour: str = INK
    bold: bool = False


def num(value):
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


class Drawing:
    def __init__(self, board):
        self.board = board
        spec = board.spec
        nut_left, nut_right = board.crossline(0)
        end_left, end_right = board.crossline(board.end_q)
        bounds = [nut_left, nut_right, end_left, end_right, *board.bridges]
        self.datum = 7 - min(p[1] for p in bounds)
        self.height = ceil(max(p[1] for p in bounds) + self.datum + 8)
        self.items = []

        def line(key, a, b, colour, width, dash=()):
            self.items.append(Line(key, self.paper(a), self.paper(b), colour, width, dash))

        def caption(key, right, value, emphasis=False):
            x, y = self.paper(right)
            self.items.append(Label(key, (x + 3, y + 0.8), value, 2.6,
                                    ACCENT if emphasis else INK, emphasis))

        line("centre", board.point(.5, 0), board.point(.5, 1), REFERENCE, .13, (4, 1, .6, 1))
        for string in range(1, spec.strings + 1):
            u = board.string_parameter(string)
            line(f"string-{string}", board.point(u, 0), board.point(u, 1), STRING, .14)
        for side, name in zip(board.edge_parameters, ("bass", "treble")):
            line(f"edge-{name}", board.point(side, 0), board.point(side, board.end_q), INK, .3)
        line("end", end_left, end_right, REFERENCE, .24)
        line("bridge", *board.bridges, REFERENCE, .29, (2, 1))
        caption("bridge-label", board.bridges[1], "SADDLE*")

        previous_y = -float("inf")
        for k in range(spec.frets + 1):
            left, right = board.crossline(division(k))
            selected = k == spec.neutral
            line(f"fret-{k}", left, right, ACCENT if selected else INK,
                 .32 if selected or k == 0 else .21)
            label = "NUT" if k == 0 else f"{k:02d}"
            if selected:
                label += " / N"
            if selected or k == 0 or (right[1] - previous_y > 4 and
                    (k == spec.frets or k % 2 or k % 12 == 0)):
                # Protect the neutral label on short instruments with tightly spaced frets.
                neutral_y = board.crossline(division(spec.neutral))[1][1]
                if selected or k == 0 or abs(right[1] - neutral_y) > 4:
                    caption(f"label-{k}", right, label, selected)
                    previous_y = right[1]

    def paper(self, point):
        return (105 + point[0], self.datum + point[1])

    @property
    def tiles(self):
        return 1 + max(0, ceil((self.height - MAX_TILE_HEIGHT) / (MAX_TILE_HEIGHT - OVERLAP)))

    @property
    def tile_height(self):
        # Equal bands keep the saddle off a nearly empty tail sheet.
        return (self.height + (self.tiles - 1) * OVERLAP) / self.tiles

    @property
    def step(self):
        return self.tile_height - OVERLAP


def scales():
    """Two orthogonal 100 mm baselines on each sheet; ticks are 5 mm apart."""
    x, y = 96, 22
    items = [
        Line("check-x", (x, y), (x + 100, y), REFERENCE, .25),
        Label("check-x-label", (x, y - 3), "X   /   0", 2.7, REFERENCE, True),
        Label("check-x-mid", (x+48, y-3), "50", 2.65, REFERENCE),
        Label("check-x-end", (x+90, y-3), "100 mm", 2.65, REFERENCE, True),
        Line("check-y", (14, 66), (14, 166), REFERENCE, .25),
        Label("check-y-label", (11, 62), "Y / 0", 2.6, REFERENCE, True),
        Label("check-y-mid", (18, 117), "50", 2.6, REFERENCE),
        Label("check-y-end", (11, 171), "100 mm", 2.6, REFERENCE, True),
    ]
    for i in range(0, 101, 5):
        tick = 3 if i % 10 == 0 else 1.5
        items.append(Line(f"x-tick-{i}", (x+i, y), (x+i, y+tick), REFERENCE, .18))
        items.append(Line(f"y-tick-{i}", (14, 66+i), (14+tick, 66+i), REFERENCE, .18))
    return items


def header(spec, fingerprint, marker):
    return [
        Label("heading", (13, 15), "Fan Datum", 6, INK, True),
        Label("sheet", (13, 21), marker, 2.9, REFERENCE, True),
        Label("plan-id", (13, 26), f"{fingerprint}   /   {spec.strings} STRINGS   /   {spec.frets} FRETS", 2.5, REFERENCE),
        Label("brief", (96, 13), f"S1 {spec.treble:g} mm   /   S{spec.strings} {spec.bass:g} mm   /   NEUTRAL {spec.neutral}", 3, INK, True),
        Line("heading-rule", (13, 30), (197, 30), REFERENCE, .2),
        *scales(),
    ]


def footer(spec, y):
    return [
        Line("footer-rule", (13, y), (197, y), REFERENCE, .2),
        Label("legend", (13, y+5), f"BASS LEFT    /    TREBLE RIGHT    /    N = NEUTRAL    /    * THEORETICAL SADDLE", 2.65, INK, True),
        Label("print", (13, y+10), "Print at Actual Size (100%). Measure both 100 mm bars. Fret lines mark slot centres.", 2.65),
        Label("spread", (13, y+15), f"Outer-string spread: nut {spec.nut_spread:g} mm, bridge {spec.bridge_spread:g} mm. Equal temperament / uncompensated.", 2.55),
    ]


def svg_item(parent, item, yshift=0):
    if isinstance(item, Line):
        attrs = {"id": item.id, "x1": num(item.a[0]), "y1": num(item.a[1]+yshift),
                 "x2": num(item.b[0]), "y2": num(item.b[1]+yshift),
                 "stroke": item.colour, "stroke-width": num(item.width)}
        if item.dash:
            attrs["stroke-dasharray"] = " ".join(map(num, item.dash))
        ET.SubElement(parent, "line", attrs)
    else:
        attrs = {"id": item.id, "x": num(item.point[0]), "y": num(item.point[1]+yshift),
                 "font-size": num(item.size), "fill": item.colour, "font-family": "Helvetica, Arial, sans-serif"}
        if item.bold:
            attrs["font-weight"] = "bold"
        ET.SubElement(parent, "text", attrs).text = item.value


def write_svg(path, drawing, fingerprint):
    height = max(174, drawing.height + BODY_TOP) + 22
    root = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg", "width":"210mm",
        "height":f"{height}mm", "viewBox": f"0 0 210 {height}", "role":"img"})
    ET.SubElement(root, "title").text = "Fan Datum / continuous full-size fret layout"
    ET.SubElement(root, "desc").text = "Bass at left. Slots extend between board edges. Coordinate units are millimetres."
    for item in header(drawing.board.spec, fingerprint, "CONTINUOUS TEMPLATE   /   1:1"):
        svg_item(root, item)
    for item in drawing.items:
        svg_item(root, item, BODY_TOP)
    for item in footer(drawing.board.spec, height-20):
        svg_item(root, item)
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def write_pdf(path, drawing, fingerprint):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas

    pdf = Canvas(str(path), pagesize=(210*mm, 297*mm), invariant=1, pageCompression=1)
    pdf.setTitle(f"Fan Datum / {fingerprint} / 1:1 A4")
    pdf.setAuthor("Fan Datum")
    pdf.setViewerPreference("PrintScaling", "None")

    def paint(item, yshift=0):
        if isinstance(item, Line):
            pdf.setStrokeColor(HexColor(item.colour))
            pdf.setLineWidth(item.width*mm)
            pdf.setDash([d*mm for d in item.dash])
            pdf.line(item.a[0]*mm, (297-item.a[1]-yshift)*mm,
                     item.b[0]*mm, (297-item.b[1]-yshift)*mm)
        else:
            pdf.setFillColor(HexColor(item.colour))
            pdf.setFont("Helvetica-Bold" if item.bold else "Helvetica", item.size*mm)
            pdf.drawString(item.point[0]*mm, (297-item.point[1]-yshift)*mm, item.value)

    for tile in range(drawing.tiles):
        start = tile * drawing.step
        for item in header(drawing.board.spec, fingerprint, f"A4 TEMPLATE   /   {tile+1:02d} OF {drawing.tiles:02d}"):
            paint(item)
        pdf.saveState()
        clip = pdf.beginPath()
        clip.rect(10*mm, (297-BODY_TOP-drawing.tile_height)*mm, 190*mm, drawing.tile_height*mm)
        pdf.clipPath(clip, stroke=0, fill=0)
        for item in drawing.items:
            paint(item, BODY_TOP - start)
        for seam in (tile, tile+1):
            if not 0 < seam < drawing.tiles:
                continue
            y = BODY_TOP + seam*drawing.step + OVERLAP/2 - start
            for x in (25, 185):
                paint(Line("join-h", (x-3,y), (x+3,y), ACCENT, .23))
                paint(Line("join-v", (x,y-3), (x,y+3), ACCENT, .23))
                paint(Label("join-label", (x-3,y+6), f"J{seam}", 2.6, ACCENT, True))
                # These two ticks exist on different physical sheets after trimming.
                above = seam == tile + 1
                witness_y = y - 25 if above else y + 25
                tag = "A" if above else "B"
                paint(Line("witness", (x-2,witness_y), (x+2,witness_y), REFERENCE, .24))
                paint(Label("witness-label", (x-2,witness_y+4), f"J{seam}{tag}", 2.55, REFERENCE, True))
        pdf.restoreState()
        paint(Label("pdf-footer", (13, 287), "ACTUAL SIZE 100%   /   Measure 0 to 100 mm on both axes.   /   BASS LEFT   /   N = NEUTRAL   /   * THEORETICAL SADDLE",
                    2.5, INK))
        pdf.showPage()
    pdf.save()
