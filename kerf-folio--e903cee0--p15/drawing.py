"""Manufacturing SVG. All geometry and single-stroke engraving are native vectors."""
import json
from xml.etree import ElementTree as ET
from record import checked_beam, lot_id, pair_widths, q, slot_series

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


def base(r, kind, width, height, nominal=None, layout=2):
    root = ET.Element(S+"svg", {"version": "1.1", "width": fmt(width)+"mm", "height": fmt(height)+"mm",
                                "viewBox": f"0 0 {fmt(width)} {fmt(height)}"})
    ET.SubElement(root, S+"title").text = f"Kerf Folio {kind} / {lot_id(r)}"
    info = {"product": "kerf-folio/1", "kind": kind, "lot": lot_id(r), "nominal_tab_mm": q(nominal) if nominal is not None else None}
    if layout > 1:
        info["layout"] = layout
    ET.SubElement(root, S+"metadata").text = json.dumps(info)
    groups = []
    for id_, color, weight in [("engrave", "#0000ff", ".18"), ("cut", "#ff0000", ".1")]:
        groups.append(ET.SubElement(root, S+"g", {"id": id_, I+"groupmode":"layer", I+"label":id_.upper(),
            "fill":"none", "stroke":color, "stroke-width":weight, "stroke-linecap":"round",
            "stroke-linejoin":"round"}))
    return root, *groups


def polygon(g, name, points):
    ET.SubElement(g, S+"polygon", {"id": name, "points": " ".join(f"{fmt(x)},{fmt(y)}" for x,y in points)})


def coupon(r, layout=2):
    widths = slot_series(r)
    kerf = r["kerf_mm"]
    radius = kerf / 2 if layout > 1 else 0
    margin = max(3, radius + 1)
    inset = max(3, radius + 1.25)
    depth = max(10, kerf + 2)
    pitch = max(14, widths[-1] + max(4, kerf + 3))
    end_web = max(6, kerf + 2)
    width = max(72, pitch * len(widths) + 10,
                (len(widths)-1)*pitch + widths[-1] + 2*(end_web + margin))
    if layout == 1:
        depth = 10
        width = max(72, pitch * len(widths) + 10)
    centers = [width/2 + (i - (len(widths)-1)/2) * pitch for i in range(len(widths))]
    top = margin
    base_y = top + depth
    ids_y = base_y + max(2.2, radius + 1.25)
    separator_y = ids_y + 8.8
    gauge_y = separator_y + 10
    bottom = gauge_y + max(4, radius + 1.25)
    root, mark, cut = base(r, "coupon", width, bottom + margin, layout=layout)
    contour = [(margin,top)]
    for i,(center, gap) in enumerate(zip(centers, widths), 1):
        left, right = center - gap/2, center + gap/2
        contour.extend([(left,top),(left,base_y),(right,base_y),(right,top)])
        label(mark, center, ids_y, f"{i:02d}", 2.4, "middle")
        label(mark, center, ids_y+4.1, fmt(gap), 1.45, "middle")
    contour.extend([(width-margin,top),(width-margin,bottom),(margin,bottom)])
    polygon(cut, "comb", contour)
    left, right = margin+inset, width-margin-inset
    line(mark, left,separator_y,right,separator_y)
    label(mark, left,separator_y+2, "KERF FOLIO", 2.7)
    label(mark, left,separator_y+8, "PATH MM", 1.65)
    label(mark, right-12,separator_y+2.3, lot_id(r), 1.75)
    x = right-20
    line(mark, x,gauge_y,x+20,gauge_y)
    for n in range(21):
        h = 2.1 if n % 5 == 0 else .9
        line(mark, x+n,gauge_y-h,x+n,gauge_y)
    label(mark, x,gauge_y-4.7,"20 MM",1.4)
    return root


def pair(r, nominal, layout=2):
    slot, tab = pair_widths(r, nominal)
    kerf = checked_beam(r)
    radius = kerf/2 if layout > 1 else 0
    margin = max(3, radius + 1)
    inset = max(3, radius + 1.25)
    gap = max(6, kerf + 2)
    depth = max(10, kerf + 2)
    shoulder_web = max(8, kerf + 2)
    body = max(37, max(slot,tab)+2*shoulder_web, 2*inset+27)
    if layout == 1:
        gap, depth, body = 6, 10, max(37, slot+16, tab+16)
    width = 2*(body+margin) + gap
    heading_y = margin + depth + max(4, radius+1.25)
    bottom = heading_y+16.65+max(3.35, radius+1.25)
    root, mark, cut = base(r, "pair", width, bottom+margin, nominal, layout)
    for i,(name, path_width) in enumerate([("slot",slot),("tab",tab)]):
        x=margin+i*(body+gap)
        mid=x+body/2
        left,right=mid-path_width/2,mid+path_width/2
        shoulder, tip = (margin,margin+depth) if i==0 else (margin+depth-1,margin)
        points=[(x,shoulder),(left,shoulder),(left,tip),(right,tip),(right,shoulder),
                (x+body,shoulder),(x+body,bottom),(x,bottom)]
        polygon(cut, name, points)
        label(mark,x+inset,heading_y,name.upper(),2.8)
        width_legend = fmt(path_width)+" MM"
        if layout > 1:
            width_legend = "PATH "+width_legend
        label(mark,x+inset,heading_y+6,width_legend,1.8)
        line(mark,x+inset,heading_y+11,x+body-inset,heading_y+11)
        label(mark,x+inset,heading_y+14,lot_id(r),1.65)
    return root


def serialize(root):
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"
