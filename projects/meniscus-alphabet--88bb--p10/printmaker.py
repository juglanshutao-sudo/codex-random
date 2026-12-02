"""Vector letterpress sheets, authored in a 700-unit portrait coordinate system."""
from pathlib import Path
from itertools import groupby
from dataclasses import dataclass
from math import sin, ceil, floor, log10
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from capillary import sag_mm

ROOT = Path(__file__).resolve().parent
W, H = 700, 700 * A3[1] / A3[0]
LEFT, RIGHT, TOP, BOTTOM = 67, 657, 208, 707
PAPER, INK = "#f7f2e4", "#222c25"
PALETTES = {
    "verdigris": ("#244e43", "#c4d5ac", "#e0e7ce", "#c96435"),
    "madder": ("#823e35", "#e3c19b", "#efe0ca", "#345b52"),
    "indigo": ("#394b66", "#c4ced6", "#e1e4df", "#aa582d"),
}
@dataclass(frozen=True)
class Window:
    low: float
    high: float
    step: float

    def y(self, mm):
        return BOTTOM - (mm-self.low)*(BOTTOM-TOP)/(self.high-self.low)

    def ticks(self):
        count = round((self.high-self.low) / (self.step/2))
        return [(self.low+i*self.step/2, i % 2 == 0) for i in range(count+1)]


def shared_window(plates):
    # The fixed reference frame includes zero. Extend only if a real interface
    # or its graphical curvature would leave it; every plate uses the same frame.
    low, high = -50, 50
    for _, _, rows in plates:
        for row in rows:
            points = (row["reservoir_mm"], row["surface_mm"],
                      row["surface_mm"] + 12*row["wall_sag_mm"])
            low = min(low, *points)
            high = max(high, *points)
    target = (high-low)/10
    decade = 10**floor(log10(target))
    step = next(m*decade for m in (1,2,5,10) if m*decade >= target)
    return Window(floor(low/step)*step, ceil(high/step)*step, step)


def fit(value, font, size, width):
    return min(size, size * width / max(1, pdfmetrics.stringWidth(value, font, size)))


def paint(color):
    return HexColor(color) if isinstance(color, str) else color


def plain(c, x, y, string, font, size, color=INK, align="left"):
    c.saveState()
    c.translate(x, y)
    c.scale(1, -1)
    c.setFillColor(paint(color))
    c.setFont(font, size)
    {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align](0, 0, string)
    c.restoreState()


def rect(c, x, y, w, h, color):
    c.setFillColor(paint(color))
    c.rect(x, y, w, h, stroke=0, fill=1)


def rule(c, x0, y0, x1, y1, color, width=.65):
    c.setStrokeColor(paint(color))
    c.setLineWidth(width)
    c.line(x0, y0, x1, y1)


def linepath(c, pts):
    path = c.beginPath()
    path.moveTo(*pts[0])
    for pos in pts[1:]:
        path.lineTo(*pos)
    return path


def panel_clip(c, x, y, width, height):
    clip = c.beginPath()
    clip.rect(x, y, width, height)
    c.clipPath(clip, stroke=0)


def label(c, x, y, value, color=INK, align="left", size=8.5):
    plain(c, x, y, value, "Index", size, color, align)


def surface_points(rec, xc, half, window):
    # Contact-line sag is enlarged 12x vertically for the visible cut.
    return [(xc + half*u, window.y(rec["surface_mm"] + 12*sag_mm(rec["radius_mm"], rec["contact_angle_deg"], u)))
            for u in [i / 24 for i in range(-24, 25)]]


def type_positions(word):
    leading = min(46, 300 / len(word))
    first = (TOP+BOTTOM)/2 - leading*(len(word)-1)/2
    return leading, [first+j*leading for j in range(len(word))]


def letters(c, xc, word, face, color, cell):
    leading, positions = type_positions(word)
    size = min(55, leading * 1.23, cell * .82)
    for ch, y in zip(word, positions):
        plain(c, xc, y+size*.31, ch, face, size, color, "center")


def glass(c, rec, xc, cell, colors, window):
    ink, stain, pale, accent = colors
    half = cell * (.30 + .13 * (rec["radius_mm"] / (rec["radius_mm"] + .60)))
    x = xc - half
    c.saveState()
    panel_clip(c, x, TOP, 2*half, BOTTOM-TOP)
    rect(c, x, TOP, 2*half, BOTTOM-TOP, PAPER)
    letters(c, xc, rec["air_word"], "Roman", ink, 2*half)
    surface = surface_points(rec, xc, half, window)
    # The closure stays below both curve and sheet, including off-sheet levels.
    closure = max(BOTTOM+1, *(p[1]+1 for p in surface))
    wet = linepath(c, surface + [(xc+half, closure), (x, closure)])
    wet.close()
    c.saveState()
    c.clipPath(wet, stroke=0)
    rect(c, x, TOP, 2*half, BOTTOM-TOP, ink)
    # Grain is drawn as short strokes along the curved contour at regular depth.
    for offset in (2.5, 6, 11.5):
        path = linepath(c, [(a, b+offset) for a,b in surface])
        c.setStrokeColor(paint(stain))
        c.setLineWidth(.55)
        c.drawPath(path)
    letters(c, xc, rec["water_word"], "Italic", PAPER, 2*half)
    c.restoreState()
    c.restoreState()
    for edge in (x, xc+half):
        rule(c, edge, TOP, edge, BOTTOM, ink, .48)


def apparatus(c, rows, colors, window):
    ink, stain, pale, accent = colors
    level = rows[0]["reservoir_mm"]
    cell = (RIGHT-LEFT) / len(rows)
    centers = [LEFT + (i+.5)*cell for i in range(len(rows))]
    rect(c, LEFT, TOP, RIGHT-LEFT, BOTTOM-TOP, pale)
    c.saveState()
    panel_clip(c, LEFT, TOP, RIGHT-LEFT, BOTTOM-TOP)
    bath = window.y(level)
    if bath < BOTTOM:
        rect(c, LEFT, max(bath, TOP), RIGHT-LEFT, BOTTOM-max(bath, TOP), stain)
        # Engraved exterior reservoir. A long, shallow wave links the word columns.
        for y in range(TOP, BOTTOM, 5):
            if y < bath+2:
                continue
            points = [(x, y+1.05*sin((x-LEFT)*.041+y*.055)) for x in range(LEFT, RIGHT+7, 5)]
            c.setStrokeColor(paint(ink))
            c.setLineWidth(.27)
            c.drawPath(linepath(c, points))
    rule(c, LEFT, bath, RIGHT, bath, accent, 1.7)
    for row, xc in zip(rows, centers):
        glass(c, row, xc, cell, colors, window)
    c.restoreState()


def draw_plate(c, title, sheet, total, state, levels, movement, rows, window):
    colors = PALETTES[movement["pigment"]]
    ink, stain, pale, accent = colors
    c.setPageSize(A3)
    c.saveState()
    scale = A3[0] / W
    c.translate(0, A3[1])
    c.scale(scale, -scale)
    rect(c, 0, 0, W, H, PAPER)

    label(c, 43, 41, title.upper(), size=11)
    label(c, 657, 41, f"PLATE   {sheet:02d} / {total:02d}", align="right", size=10)
    rule(c, 43, 52, 657, 52, INK, 1)
    name = movement["title"]
    plain(c, 40, 145, name, "Italic", fit(name, "Italic", 96, 495), ink)
    label(c, 657, 116, "RESERVOIR", align="right")
    plain(c, 657, 141, f'{rows[0]["reservoir_mm"]:+g} mm', "Roman", 24, INK, "right")

    bath = window.y(rows[0]["reservoir_mm"])
    cell = (RIGHT-LEFT)/len(rows)
    for i in range(len(rows)):
        label(c, LEFT+(i+.5)*cell, 199, f"{i+1:02d}", align="center")
    apparatus(c, rows, colors, window)
    for mm, big in window.ticks():
        y = window.y(mm)
        rule(c, LEFT - (9 if big else 4), y, LEFT-1, y, INK, .7)
        if big:
            label(c, LEFT-13, y+2.7, f"{mm:+.3g}" if mm else "0", align="right", size=8)
    rule(c, RIGHT, bath, RIGHT+5, bath, accent, 1.5)
    label(c, RIGHT+7, bath+2.8, "BATH", accent, size=7.5)
    label(c, LEFT-13, TOP-10, "mm", align="right", size=8)
    rule(c, LEFT, TOP, RIGHT, TOP, ink)
    rule(c, LEFT, BOTTOM, RIGHT, BOTTOM, ink)
    label(c, 43, 747, "AIR")
    plain(c, 113, 751, movement["air"], "Roman", fit(movement["air"], "Roman", 31, 544), INK)
    label(c, 43, 790, "WATER", ink)
    plain(c, 113, 794, movement["water"], "Italic", fit(movement["water"], "Italic", 31, 544), ink)
    rule(c, 43, 821, 657, 821, INK, .8)
    label(c, 43, 852, "READING THE GLASS", size=9)
    plain(c, 43, 878, "Each curve cuts two words. Fragments in air keep their upright type.", "Roman", 13.8)
    plain(c, 43, 899, "As the bath rises, italic letters surface in the ink.", "Roman", 13.8)
    label(c, 657, 852, "EXPOSURE", align="right", size=9)
    for j in range(len(levels)):
        x = 657 - (len(levels)-j)*10 + 5
        c.setFillColor(paint(accent if j == state else pale))
        c.setStrokeColor(paint(ink))
        c.setLineWidth(.55)
        c.circle(x, 876, 3.15, fill=1, stroke=1)
    label(c, 43, 952, "A HYDROSTATIC POEM", size=8)
    label(c, 657, 952, "WALL CURVATURE ENLARGED 12x", align="right", size=8)
    c.restoreState()
    c.showPage()


def register_faces():
    import reportlab
    base = ROOT / "assets"
    pdfmetrics.registerFont(TTFont("Roman", base / "LiberationSerif-Regular.ttf"))
    pdfmetrics.registerFont(TTFont("Italic", base / "LiberationSerif-Italic.ttf"))
    pdfmetrics.registerFont(TTFont("Index", Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"))


def print_pdf(path, score, levels, plates):
    register_faces()
    c = Canvas(str(path), pagesize=A3, invariant=True, pageCompression=1)
    c.setTitle(score["edition"])
    c.setAuthor("Meniscus Alphabet Editions")
    window = shared_window(plates)
    for i, (move, state, rows) in enumerate(plates, 1):
        c.bookmarkPage(f"plate-{i}")
        c.addOutlineEntry(f"{move['title']} / {levels[state]:+g} mm", f"plate-{i}", 0)
        draw_plate(c, score["edition"], i, len(plates), state, levels, move, rows, window)
    c.save()


def fragments(row, window):
    """Sample each letter's typographic grid centre along the tube axis."""
    cut = window.y(row["surface_mm"])
    dry, wet = row["air_word"], row["water_word"]
    dry_marks = "".join(ch if y < cut else "·" for ch,y in zip(dry, type_positions(dry)[1]))
    wet_marks = "".join(ch if y >= cut else "·" for ch,y in zip(wet, type_positions(wet)[1]))
    return dry_marks, wet_marks


def witness(group, window):
    # Pick a tube whose sampled letters actually change across this spread.
    def changes(i):
        states = [fragments(rows[i], window) for _,_,rows in group]
        return sum(sum(a != b for a,b in zip("".join(prev), "".join(after)))
                   for prev,after in zip(states,states[1:]))
    return max(range(len(group[0][2])), key=changes)


def draw_strip(c, name, group, window):
    colors = PALETTES[group[0][0]["pigment"]]
    ink, stain, pale, accent = colors
    move, _, first = group[0]
    movement_id = first[0]["movement"]
    c.saveState()
    scale = A3[0]/W
    c.translate(0,A3[0])
    c.scale(scale, -scale)
    rect(c, 0, 0, H, W, PAPER)
    label(c, 37, 38, name.upper(), size=11)
    label(c, H-37, 38, f"READING STRIP   /   MOVEMENT {movement_id:02d}", align="right", size=10)
    rule(c, 37, 50, H-37, 50, INK, 1)
    title = move["title"]
    plain(c, 34, 137, title, "Italic", fit(title, "Italic", 86, 413), ink)
    for field, face, y in (("air","Roman",98),("water","Italic",133)):
        label(c, 477, y-2, field.upper(), ink)
        verse = move[field]
        plain(c, 522, y, verse, face, fit(verse,face,24,H-558), ink)
    focus = witness(group,window)
    panel_w, gap = 290, 22
    start = (H - (len(group)*panel_w + (len(group)-1)*gap))/2
    for j, (_,state,rows) in enumerate(group):
        x = start+j*(panel_w+gap)
        mm = rows[0]["reservoir_mm"]
        label(c, x, 199, f"EXPOSURE {state+1:02d}")
        plain(c, x+panel_w, 202, f"{mm:+g} mm", "Italic", 27, ink, "right")
        thick = panel_w/(RIGHT-LEFT)
        bottom = 225 + (BOTTOM-TOP)*thick
        c.saveState()
        c.translate(x-LEFT*thick, 225-TOP*thick)
        c.scale(thick,thick)
        apparatus(c,rows,colors,window)
        c.restoreState()
        rule(c,x,225,x+panel_w,225,ink)
        rule(c,x,bottom,x+panel_w,bottom,ink)
        xmark = x+(focus+.5)*panel_w/len(rows)
        flag = linepath(c,[(xmark, bottom+1),(xmark-3,bottom+6),(xmark+3,bottom+6)])
        flag.close()
        c.setFillColor(paint(ink))
        c.drawPath(flag,fill=1,stroke=0)
        label(c,x,bottom+37,f"TUBE {focus+1:02d}   /   TYPE CENTRES",ink,size=9)
        dry,wet = fragments(rows[focus],window)
        for word,face,tag,dy in ((dry,"Roman","AIR",70),(wet,"Italic","WATER",102)):
            label(c,x,bottom+dy-4,tag)
            plain(c,x+51,bottom+dy,word,face,32,ink)
    rule(c,37,606,H-37,606,INK,.8)
    matched = group[0][2][focus]
    plain(c,37,642, f'Tube {focus+1:02d} pairs "{matched["air_word"]}" with "{matched["water_word"]}".', "Roman",17,ink)
    plain(c,H-37,642,"Dots mark hidden letter centres. The curves cut the actual type.","Roman",14,INK,"right")
    label(c,37,678,"A HYDROSTATIC POEM",size=8)
    label(c,H-37,678,"SHARED HEIGHT SCALE ACROSS THE EDITION",align="right",size=8)
    c.restoreState()
    c.showPage()


def print_strips(path, score, plates):
    c = Canvas(str(path), pagesize=(A3[1],A3[0]), invariant=True, pageCompression=1)
    c.setTitle(score["edition"]+" / Reading strips")
    c.setAuthor("Meniscus Alphabet Editions")
    window = shared_window(plates)
    for _,items in groupby(plates, key=lambda item:item[2][0]["movement"]):
        items = list(items)
        for start in range(0,len(items),3):
            group = items[start:start+3]
            dest = f"strip-{group[0][2][0]['plate']}"
            c.bookmarkPage(dest)
            c.addOutlineEntry(f"{group[0][0]['title']} / exposures {start+1}-{start+len(group)}",dest)
            draw_strip(c, score["edition"], group, window)
    c.save()
