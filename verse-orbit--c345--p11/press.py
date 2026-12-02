"""Lay out a two-way poem as a self-contained, A4 outline print."""
from hashlib import sha256
import json
from math import cos, sin, pi, floor
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
PAPER, INK, LIGHT, RUST = "#f5efdc", "#192e2c", "#a89c7c", "#993d28"
TAU = 2*pi

def el(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

def draw_text(g, atlas, used, text, x, y, size, fill=INK, align="start", spacing=0):
    widths = [(atlas[c][1] / atlas[c][0]) * size for c in text]
    total = sum(widths) + max(0, len(text)-1) * spacing
    if align == "middle":
        x -= total/2
    if align == "end":
        x -= total
    group = el(g, "g", fill=fill, aria_label=text)
    for char, width in zip(text, widths):
        if char != " ":
            used.add(char)
            scale = size/atlas[char][0]
            node = el(group, "use", transform=f"translate({x:.3f},{y:.3f}) scale({scale:.7f},{-scale:.7f})")
            node.set("xlink:href", f"#c{ord(char)}")
        x += width + spacing
    return group

def point(degrees, radius):
    angle = degrees*pi/180
    return 420 + radius*sin(angle), 569 - radius*cos(angle)

def line(g, p, q, colour=LIGHT, width=1):
    el(g, "path", d=f"M{p[0]:.2f},{p[1]:.2f} L{q[0]:.2f},{q[1]:.2f}",
       stroke=colour, stroke_width=width, fill="none")

def coastline(g, words):
    # Smoothly join a distinct radial signal at each verb. The inner and
    # outer tide scales drift in opposite directions across each contour.
    values = [sha256(w.encode()).digest() for w in words]
    def sample(angle, channel):
        phase = (angle % TAU)/TAU * len(values)
        left = floor(phase)
        t = (1-cos(pi*(phase-left)))/2
        return ((1-t)*values[left][channel] + t*values[(left+1)%len(values)][channel])/255
    for band in range(48):
        t = band/47
        points = []
        for step in range(160):
            a = TAU*step/160
            outer = 136 + 42*sample(a, 0) + 10*sin(3*a+1)
            inner = 14 + 13*sample(a, 1)
            radius = (1-t)*inner+t*outer
            radius += 6*sin(3*a+TAU*t)*sin(t*pi) + 6*sin(7*a-3*t)*t
            x = 420 + 35*(1-t) + radius*(1.05*cos(a) + 0.16*sin(a))
            y = 569 - 16*(1-t) + radius*(0.74*sin(a) - 0.24*cos(a))
            points.append(f"{x:.1f},{y:.1f}")
        colour = RUST if 14 <= band <= 17 else INK
        el(g, "path", d="M"+" ".join(points)+"Z", fill="none", stroke=colour,
           stroke_width=1.15 if band % 6 == 0 else 0.75)

def render(work, font=None, index=2):
    atlas = json.loads((ROOT/"assets/type.json").read_text(encoding="utf-8"))
    missing = set(work["title"] + work["ring"]) - atlas.keys()
    if missing:
        if not font:
            raise ValueError("缺少字模："+"".join(sorted(missing))+"。可用 --font 指定本地字体；独立字体文件请加 --index 0。")
        from assets.build_type import outlines
        atlas.update(outlines(font, index, missing))
    root = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg",
        "xmlns:xlink":"http://www.w3.org/1999/xlink", "width":"210mm", "height":"297mm",
        "viewBox":"0 0 840 1188", "role":"img", "aria-labelledby":"title desc"})
    el(root, "title", id="title").text = work["title"] + " · 回文轨道"
    el(root, "desc", id="desc").text = "顺读："+"，".join(work["forward"])+"。逆读："+"，".join(work["return"])+"。"
    el(root, "metadata", id="edition").text = json.dumps(work, ensure_ascii=False, sort_keys=True)
    el(root, "metadata", id="edition-rights").text = (
        "Original print and vocabulary: Verse Orbit contributors, CC BY 4.0. "
        "Bundled outlines: Noto Serif CJK SC, © 2017–2024 Adobe, SIL OFL 1.1. "
        "Supplemental glyphs supplied with --font retain their source license."
    )
    defs = el(root, "defs")
    used = set()
    def text(s, x, y, size, fill=INK, align="start", spacing=0, parent=root):
        return draw_text(parent, atlas, used, s, x, y, size, fill, align, spacing)
    el(root, "rect", width=840, height=1188, fill=PAPER)
    text("回文轨道", 62, 64, 18, spacing=3)
    text("VERSE ORBIT", 175, 62, 13, spacing=1.8)
    inscription = json.dumps([work["title"], work["ring"]], ensure_ascii=False, separators=(",", ":"))
    plate = sha256(inscription.encode("utf-8")).hexdigest()[:10].upper()
    text(f"SEED {work['seed']:06d} / PLATE {plate}", 778, 62, 13, align="end", spacing=1.5)
    line(root,(62,83),(778,83), INK,1.4)
    title_size = min(90, 470/len(work["title"]))
    text(work["title"], 57, 195, title_size, spacing=5)
    text("REVERSIBLE", 778, 167, 18, RUST, "end", 1)
    text("POEM", 778, 193, 18, RUST, "end", 1)
    coast = el(root, "g", id="estuary")
    coastline(coast, work["forward"])

    sequence = work["ring"]
    n = len(sequence)
    # Inner rail is unbroken; small radial ticks identify the noun stops.
    el(root, "circle", cx=420, cy=569, r=211, stroke=LIGHT, stroke_width=0.9, fill="none")
    for j in range(n*4):
        angle = 360*j/(n*4)
        length = 10 if j%8 == 0 else 4
        line(root, point(angle,209), point(angle,209-length), LIGHT,0.85)
    route = el(root, "g", id="poem-ring")
    for i, char in enumerate(sequence):
        a = 360*i/n
        radius = 264 if i%2 == 0 else 258
        x,y = point(a,radius)
        size = 67 if i%2 == 0 else 34
        letter = text(char,x,y+size*0.37,size,INK if i%2==0 else RUST,"middle",parent=route)
        letter.set("data-position", str(i))
    x,y = point(0, 312)
    el(root, "path", d=f"M{x-5},{y-7} h10 l-5,8 Z", fill=RUST)

    line(root,(62,887),(778,887),INK,1.4)
    for x, name, english, direction, color in [(62,"顺读","CLOCKWISE","forward",INK),
                                               (439,"逆读","COUNTERCLOCKWISE","return",RUST)]:
        text(name, x, 925, 22, color)
        text(english, x+64, 924, 12, color, spacing=1.1)
        rows = work[direction]
        for i in range(0, len(rows), 3):
            for col, phrase in enumerate(rows[i:i+3]):
                text(phrase, x+col*105, 974+(i//3)*40, 26, color)
    line(root,(62,1091),(778,1091),LIGHT)
    text("从"+work["anchor"]+"起", 62, 1126, 18, RUST)
    text("沿环每三字成句", 156, 1126, 17)
    text("末字留作下句首", 302, 1126, 17)
    text(f"{work['length']} 句 / {n} 字", 778, 1125, 14, align="end", spacing=1)
    for char in sorted(used):
        el(defs, "path", id=f"c{ord(char)}", d=atlas[char][2])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"
