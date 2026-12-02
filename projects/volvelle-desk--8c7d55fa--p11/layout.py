"""Write the two true-size vector sheets. Geometry is in page millimetres."""
import math
import os
import subprocess
import xml.etree.ElementTree as ET
from functools import lru_cache
import unicodedata

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

CX, CY = 105, 138
INK, PINE, RUST, PALE = "#172f34", "#18534e", "#a53e28", "#d8e9e0"
SVG = "http://www.w3.org/2000/svg"


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {key.replace("_", "-"): str(v) for key, v in attrs.items()})


def circle(parent, radius, **attrs):
    return node(parent, "circle", cx=CX, cy=CY, r=radius, **attrs)


def rule(parent, x1, y1, x2, y2, **attrs):
    return node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, **attrs)


def radial(radius, angle):
    theta = math.radians(angle)
    return CX + radius * math.sin(theta), CY - radius * math.cos(theta)


class Letterpress:
    def __init__(self):
        path = os.environ.get("VOLVELLE_FONT")
        index = os.environ.get("VOLVELLE_FONT_INDEX", "0")
        if not path:
            try:
                match = subprocess.check_output(
                    ["fc-match", "-f", "%{file}\n%{index}", "Noto Sans CJK SC"], text=True,
                    stderr=subprocess.DEVNULL,
                ).splitlines()
                path, index = match
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                raise ValueError("安装 Noto Sans CJK SC 和 fontconfig，或设置 VOLVELLE_FONT。") from exc
        self.font = TTFont(path, fontNumber=int(index), lazy=True)
        self.glyphs = self.font.getGlyphSet()
        self.map = self.font.getBestCmap()
        self.unit = self.font["head"].unitsPerEm
        self.name = self.font["name"].getDebugName(6)
        self.used = set()

    @lru_cache(maxsize=2048)
    def glyph(self, ch):
        name = self.map.get(ord(ch))
        if name is None:
            raise ValueError(f"字库缺少 {ch!r}，请选择涵盖此字符的字体。")
        pen = SVGPathPen(self.glyphs)
        self.glyphs[name].draw(pen)
        return self.glyphs[name].width, pen.getCommands()

    def width(self, label):
        return sum(self.glyph(ch)[0] for ch in label) / self.unit

    def text(self, parent, label, x, y, size, *, fill=INK, align="middle", width=None, floor=2.4, role=None):
        label = unicodedata.normalize("NFC", label)
        advance = self.width(label)
        if width:
            size = min(size, width / max(advance, 0.001))
        if size < floor:
            raise ValueError(f"文字 {label!r} 在可用空间中低于 {floor:g} mm，请缩短或减少档位。")
        shift = {"middle": 0.5, "start": 0, "end": 1}[align] * size * advance
        scale = size / self.unit
        group = node(parent, "g", fill=fill, transform=f"translate({x-shift:.5f} {y:.5f}) scale({scale:.8f} {-scale:.8f})", aria_label=label)
        if role is not None:
            group.set("id", role)
        offset = 0
        for ch in label:
            adv, path = self.glyph(ch)
            if path:
                self.used.add(ch)
                node(group, "use", href=f"#u{ord(ch):x}", **{"{http://www.w3.org/1999/xlink}href":f"#u{ord(ch):x}"}, x=offset)
            offset += adv
        return size

    def definitions(self, root):
        defs = ET.Element("defs")
        root.insert(0, defs)
        for ch in sorted(self.used):
            node(defs, "path", id=f"u{ord(ch):x}", d=self.glyph(ch)[1])
        self.used.clear()


def format_page(press, design, kind):
    root = ET.Element("svg", xmlns=SVG, width="210mm", height="297mm", viewBox="0 0 210 297")
    ET.SubElement(root, "title").text = unicodedata.normalize("NFC", design["title"]) + f" · {kind}"
    node(root, "rect", x=0, y=0, width=210, height=297, fill="white")
    txt = press.text
    rule(root, 15, 15, 195, 15, stroke=PINE, stroke_width=1.05)
    txt(root, "转盘密窗   /   PAPER INSTRUMENTS", 15, 23, 3, align="start", fill=PINE)
    txt(root, "PLATE   " + ("01 / 02" if kind == "face" else "02 / 02"), 195, 23, 3, align="end", fill=PINE)
    txt(root, "窗面" if kind == "face" else "底盘", 15, 39, 11.2, align="start")
    txt(root, "WINDOW PLATE" if kind == "face" else "INDEX WHEEL", 195, 38, 3.4, align="end", fill=PINE)
    rule(root, 15, 44, 195, 44, stroke=INK, stroke_width=0.26)
    txt(root, "裁装说明", 15, 244, 4.7, align="start")
    if kind == "face":
        lines = ["沿两片的赤色圆线剪下，沿窗内缘中心线切掉标记区域。", "两张印面朝上，窗面在上；穿入纸铆钉，留出能转动的间隙。"]
    else:
        lines = ["沿外圆与轴孔赤线裁切。将底盘放在窗面下，露出外圈名称。", "握住窗面，转动外缘。把名称的刻线对准三角指针，读取格位。"]
    for idx, line in enumerate(lines):
        txt(root, line, 15, 254 + idx * 7, 3.35, align="start")
    rule(root, 15, 270, 195, 270, stroke=INK, stroke_width=0.25)
    txt(root, "A4   /   100% 原寸", 15, 280, 3.1, align="start", fill=PINE)
    rule(root, 145, 279, 195, 279, stroke=INK, stroke_width=0.4, id="scale-50mm")
    for xx in (145, 195):
        rule(root, xx, 277.5, xx, 280.5, stroke=INK, stroke_width=0.4)
    txt(root, "50 mm  校尺", 170, 286, 2.8)
    return root


def readout(press, group, value, index, count, mid, width_at):
    """Keep a word or numeric shelf code intact when choosing a line break."""
    value = unicodedata.normalize("NFC", value)
    one_y = mid + 4.3
    available = width_at(one_y)
    stamp = f"{index:02d} / {count:02d}" if count <= 12 else f"{index:02d}"
    if press.width(value) * 3.15 <= available:
        press.text(group, stamp, CX, mid-2, 2.65, fill=PINE, width=width_at(mid-2))
        press.text(group, value, CX, one_y, 4.15, width=available, floor=2.8)
        return
    first_y, second_y = mid+0.1, mid+5.4
    options = []
    for at in range(1,len(value)):
        left, right = value[:at], value[at:]
        if not left.strip() or not right.strip() or right[0].isspace():
            continue
        if left[-1].isascii() and right[0].isascii() and left[-1].isalnum() and right[0].isalnum():
            continue
        if unicodedata.category(right[0]).startswith("M"):
            continue
        if unicodedata.category(right[0]) in ("Pe","Pf","Po") or unicodedata.category(left[-1]) in ("Ps","Pi"):
            continue
        left_width, right_width = press.width(left), press.width(right)
        if min(left_width, right_width) <= 0:
            continue
        size = min(4.0, width_at(first_y)/left_width, width_at(second_y)/right_width)
        imbalance = abs(left_width-right_width)
        options.append((size, left[-1].isspace(), -imbalance, left, right))
    if options:
        size, _, _, left, right = max(options)
        if size >= 2.8:
            press.text(group, stamp, CX, mid-5.1, 2.65, fill=PINE, width=width_at(mid-5.1))
            press.text(group, left, CX, first_y, size, floor=2.8)
            press.text(group, right, CX, second_y, size, floor=2.8)
            return
    press.text(group, stamp, CX, mid-2, 2.65, fill=PINE, width=width_at(mid-2))
    press.text(group, value, CX, one_y, 4.15, width=available, floor=2.8)


def build_pages(d, dest):
    press = Letterpress()
    r = d["wheel_radius_mm"]
    face_r = r - 10
    hole = d["pivot_diameter_mm"] / 2
    n = len(d["entries"])
    half = min(26, 180 / n * d["window_fraction"])
    near, far = 0.48 * r, 0.73 * r
    side = math.tan(math.radians(half))
    face = format_page(press, d, "face")
    circle(face, face_r, id="face-cut", fill="#f8f6ec", stroke=RUST, stroke_width=.32)
    for rr, weight in ((face_r-2, .25), (face_r-3.3, .65)):
        circle(face, rr, fill="none", stroke=PINE, stroke_width=weight)
    for i in range(96):
        a = i * 3.75
        start = radial(face_r-3.5, a)
        end = radial(face_r-(5.1 if i%4 == 0 else 4.25), a)
        rule(face, *start, *end, stroke=PINE, stroke_width=.23)
    top = CY - face_r
    node(face, "polygon", points=f"{CX},{top+.7} {CX-2.6},{top+4} {CX+2.6},{top+4}", fill=RUST, id="pointer")
    pts = [(CX-near*side, CY-near), (CX-far*side, CY-far), (CX+far*side, CY-far), (CX+near*side, CY-near)]
    node(face, "polygon", id="aperture", points=" ".join(f"{x:.5f},{y:.5f}" for x,y in [*pts, pts[0]]), fill="white", stroke=RUST, stroke_width=.32)
    press.text(face, "剪去", CX, CY-(near+far)/2+1, 3.3, fill=RUST)
    press.text(face, "读数窗   /   READOUT", CX, CY-near+6, 2.65, fill=PINE)
    circle(face, 7.5, fill="none", stroke=PINE, stroke_width=.25)
    circle(face, hole, id="pivot", fill="white", stroke=RUST, stroke_width=.32)
    press.text(face, d["title"], CX, CY+23, 9.4, width=face_r*1.4, floor=4.2, role="heading-title")
    press.text(face, d["subtitle"], CX, CY+32, 3.3, fill=PINE, width=face_r*1.42, role="heading-subtitle")
    rule(face, CX-15, CY+39, CX+15, CY+39, stroke=RUST, stroke_width=.55)
    press.text(face, f"{n:02d} 档   /   对线读取", CX, CY+47, 2.95, fill=PINE)
    press.definitions(face)
    wheel = format_page(press, d, "wheel")
    circle(wheel, r, id="wheel-cut", fill="white", stroke=RUST, stroke_width=.32)
    circle(wheel, r-1.2, fill="none", stroke=PINE, stroke_width=.3)
    circle(wheel, face_r-.6, fill="none", stroke=PINE, stroke_width=.24)
    circle(wheel, hole, id="pivot", fill="white", stroke=RUST, stroke_width=.32)
    gap = d["cut_error_mm"] + d["pivot_play_mm"] + far*math.radians(d["alignment_deg"]) + 1.5
    def width_at(baseline):
        available = min(2*((CY-baseline)*side-gap),76)
        if available < 3:
            raise ValueError("窗口的容差预算超过可用宽度，请放宽窗口或降低误差。")
        return available
    key_radius = r - 5.2
    for i,row in enumerate(d["entries"]):
        angle = i * 360/n
        key = node(wheel, "g", id=f"key-{i+1}", transform=f"rotate({angle:.7f} {CX} {CY})")
        key_width = min(2 * key_radius*math.sin(math.pi/n)-5, .60*r)
        press.text(key, row["key"], CX, CY-key_radius+1.15, 3.45, width=key_width, floor=2.6)
        rule(wheel, *radial(face_r+0.4,angle), *radial(face_r+2.3,angle), id=f"mark-{i+1}", stroke=RUST, stroke_width=.4)
        val = node(wheel, "g", id=f"value-{i+1}", transform=f"rotate({angle:.7f} {CX} {CY})")
        mid = CY-(near+far)/2
        readout(press,val,row["value"],i+1,n,mid,width_at)
    press.definitions(wheel)
    ET.register_namespace("xlink","http://www.w3.org/1999/xlink")
    for name,page in (("face",face),("wheel",wheel)):
        ET.ElementTree(page).write(dest / f"{name}.svg",encoding="utf-8",xml_declaration=True)
    return press.name
