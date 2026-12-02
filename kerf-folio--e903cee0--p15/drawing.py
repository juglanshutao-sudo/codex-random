"""Manufacturing SVG. All geometry and single-stroke engraving are native vectors."""
import json
from xml.etree import ElementTree as ET
from record import lot_id, pair_widths, q, slot_series

NS = "http://www.w3.org/2000/svg"
INK = "http://www.inkscape.org/namespaces/inkscape"
# The Inkscape namespace uses www.inkscape.org, including for offline documents.
ET.register_namespace("", NS)
ET.register_namespace("inkscape", INK)
S = "{" + NS + "}"
I = "{" + INK + "}"

# Single-stroke capitals on a 3-by-5 grid. Each string is a pen-down stroke.
FONT = {
    "0":"b d j n l f b", "1":"d b n m o", "2":"a b c f i g m o", "3":"a c i g i o m",
    "4":"a g i c o", "5":"c a g i l o m", "6":"c b d j m o i g", "7":"a c n",
    "8":"b d h f b/h j n l h", "9":"i g a c o m",
    "A":"m d b f o/g i", "B":"m a b f h g/h l n m", "C":"c b d j n o",
    "D":"m a b f l n m", "E":"c a m o/g i", "F":"m a c/g i",
    "G":"c b d j n o i h", "H":"a m/c o/g i", "I":"a c/b n/m o",
    "J":"a c l n m", "K":"a m/c g o", "L":"a m o", "M":"m a h c o",
    "N":"m a o c", "O":"b d j n l f b", "P":"m a b f h g",
    "Q":"b d j n l f b/h o", "R":"m a b f h g/h o", "S":"c b d g i l n m",
    "T":"a c/b n", "U":"a j n l c", "V":"a n c", "W":"a m h o c",
    "X":"a o/c m", "Y":"a h c/h n", "Z":"a c m o",
    ".":"n o", "-":"g i", "/":"m c", "+":"g i/e k", " ":""
}


def fmt(value):
    return f"{value:.8f}".rstrip("0").rstrip(".") or "0"


def label(group, x, y, text, height=2.0, anchor="start"):
    advance = height * .87
    if anchor == "middle":
        x -= ((len(text) - 1) * advance + height * .57) / 2
    commands = []
    for index, char in enumerate(text):
        if char == ".":
            px, py = x + advance * index + .23 * height, y + height
            commands.append(f"M{fmt(px)} {fmt(py)} L{fmt(px+.07*height)} {fmt(py)}")
            continue
        for stroke in FONT[char].split("/"):
            for n, cell in enumerate(stroke.split()):
                col, row = (ord(cell) - 97) % 3, (ord(cell) - 97) // 3
                px = x + advance * index + col * height * .285
                py = y + row * height / 4
                commands.append(f"{'M' if n == 0 else 'L'}{fmt(px)} {fmt(py)}")
    return ET.SubElement(group, S+"path", {"d": " ".join(commands), "aria-label": text})


def line(group, x1, y1, x2, y2):
    return ET.SubElement(group, S+"path", {"d": f"M{fmt(x1)} {fmt(y1)} L{fmt(x2)} {fmt(y2)}"})


def base(r, kind, width, height, nominal=None):
    root = ET.Element(S+"svg", {"version": "1.1", "width": fmt(width)+"mm", "height": fmt(height)+"mm",
                                "viewBox": f"0 0 {fmt(width)} {fmt(height)}"})
    ET.SubElement(root, S+"title").text = f"Kerf Folio {kind} / {lot_id(r)}"
    ET.SubElement(root, S+"metadata").text = json.dumps({"product": "kerf-folio/1", "kind": kind,
        "lot": lot_id(r), "nominal_tab_mm": nominal})
    groups = []
    for id_, color, weight in [("engrave", "#0000ff", ".18"), ("cut", "#ff0000", ".1")]:
        groups.append(ET.SubElement(root, S+"g", {"id": id_, I+"groupmode":"layer", I+"label":id_.upper(),
            "fill":"none", "stroke":color, "stroke-width":weight, "stroke-linecap":"round",
            "stroke-linejoin":"round"}))
    return root, *groups


def polygon(g, name, points):
    ET.SubElement(g, S+"polygon", {"id": name, "points": " ".join(f"{fmt(x)},{fmt(y)}" for x,y in points)})


def coupon(r):
    widths = slot_series(r)
    pitch = max(14, widths[-1] + max(4, r["kerf_mm"]+3))
    width = max(72, pitch * len(widths) + 10)
    centers = [width/2 + (i - (len(widths)-1)/2) * pitch for i in range(len(widths))]
    root, mark, cut = base(r, "coupon", width, 41)
    contour = [(3,3)]
    for i,(center, gap) in enumerate(zip(centers, widths), 1):
        left, right = center - gap/2, center + gap/2
        contour.extend([(left,3),(left,13),(right,13),(right,3)])
        label(mark, center, 15.2, f"{i:02d}", 2.4, "middle")
        label(mark, center, 19.3, fmt(gap), 1.45, "middle")
    contour.extend([(width-3,3),(width-3,38),(3,38)])
    polygon(cut, "comb", contour)
    line(mark, 6,24,width-6,24)
    label(mark, 6,26, "KERF FOLIO", 2.7)
    label(mark, 6,32, "PATH MM", 1.65)
    label(mark, width-6-12,26.3, lot_id(r), 1.75)
    x = width - 26
    line(mark, x,34,x+20,34)
    for n in range(21):
        h = 2.1 if n % 5 == 0 else .9
        line(mark, x+n,34-h,x+n,34)
    label(mark, x,29.3,"20 MM",1.4)
    return root


def pair(r, nominal):
    slot, tab = pair_widths(r, nominal)
    body = max(37, slot+16, tab+16)
    width = 2*body + 12
    root, mark, cut = base(r, "pair", width, 40, nominal)
    for i,(name, path_width) in enumerate([("slot",slot),("tab",tab)]):
        x=3+i*(body+6)
        mid=x+body/2
        left,right=mid-path_width/2,mid+path_width/2
        shoulder, tip = (3,13) if i==0 else (12,3)
        points=[(x,shoulder),(left,shoulder),(left,tip),(right,tip),(right,shoulder),
                (x+body,shoulder),(x+body,37),(x,37)]
        polygon(cut, name, points)
        label(mark,x+3,17,name.upper(),2.8)
        label(mark,x+3,23,fmt(path_width)+" MM",1.8)
        line(mark,x+3,28,x+body-3,28)
        label(mark,x+3,31,lot_id(r),1.65)
    return root


def serialize(root):
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"
