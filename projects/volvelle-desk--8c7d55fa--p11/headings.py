"""Reconstruct the two printed headings from portable glyph outlines and check the ink."""
import hashlib
import json
import math
import re
import unicodedata
import xml.etree.ElementTree as ET

import fitz
import numpy as np
from PIL import Image, ImageFilter

from proof import NS, as_pdf, layer, printed_line

TAG = "{" + NS + "}"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?"
PLACEMENT = re.compile(rf"translate\(({NUMBER}) ({NUMBER})\) scale\(({NUMBER}) ({NUMBER})\)")
DENSITY = 8


def heading_sheet(face, design):
    """Keep only glyph outlines, offsets and placement. Exclude overlays and visibility styles."""
    hub = layer(face, "pivot")
    children = list(face)
    start = children.index(hub) + 1  # Also locates the unmarked, original format-1 lines.
    defs = face.find(TAG + "defs")
    if defs is None:
        raise ValueError("窗面缺少字形轮廓")
    paths = {item.get("id"): item.get("d") for item in defs if item.tag == TAG+"path"}
    if len(paths) != len(list(defs)):
        raise ValueError("窗面字形轮廓不唯一")
    sheet = ET.Element(TAG+"svg",width="210mm",height="297mm",viewBox="0 0 210 297")
    copied = ET.SubElement(sheet,TAG+"defs")
    used = set()
    hashes = {}
    markers = []
    for index, (field, offset) in enumerate((("title",23),("subtitle",32))):
        name = "主标题" if index == 0 else "副标题"
        if start+index >= len(children):
            raise ValueError(f"窗面缺少{name}")
        line = children[start+index]
        role = line.get("id")
        markers.append(role)
        expected = unicodedata.normalize("NFC", design[field])
        if (line.tag != TAG+"g" or role not in (None,"heading-"+field)
                or printed_line(line) != expected):
            raise ValueError(f"窗面{name}字形与设计源不符")
        location = line.get("transform","")
        placement = PLACEMENT.fullmatch(location)
        if not placement:
            raise ValueError(f"窗面{name}定位无效")
        x,y,sx,sy = map(float, placement.groups())
        if (not all(map(math.isfinite,(x,y,sx,sy))) or sx <= 0 or sx != -sy
                or abs(y-float(hub.get("cy"))-offset) > .001):
            raise ValueError(f"窗面{name}未在规定位置横排")
        clean = ET.SubElement(sheet,TAG+"g",transform=location,fill="#172f34" if index==0 else "#18534e")
        # Hash the source spelling used in print, geometry and outlines at creation.
        # The editable source retains the author's original code points.
        record = [field,expected,location]
        for glyph in line:
            ref = glyph.get("href")[1:]
            path = paths.get(ref)
            if not path:
                raise ValueError(f"窗面{name}缺少 {ref} 的实际轮廓")
            if ref not in used:
                ET.SubElement(copied,TAG+"path",id=ref,d=path)
                used.add(ref)
            position = glyph.get("x","")
            if not re.fullmatch(NUMBER,position) or not math.isfinite(float(position)):
                raise ValueError(f"窗面{name}字形位置无效")
            ET.SubElement(clean,TAG+"use",href="#"+ref,x=position,
                          attrib={"{http://www.w3.org/1999/xlink}href":"#"+ref})
            record.append([ref,position,path])
        hashes[field] = hashlib.sha256(json.dumps(record,ensure_ascii=False).encode()).hexdigest()
    if any(markers) and not all(markers):
        raise ValueError("窗面标题的版次标记不完整")
    return ET.tostring(sheet), hashes, all(markers)


def heading_bitmap(page, clip):
    pm = page.get_pixmap(matrix=fitz.Matrix(DENSITY*25.4/72,DENSITY*25.4/72),
                         clip=clip, colorspace=fitz.csGRAY, alpha=False)
    pixels = np.frombuffer(pm.samples,dtype=np.uint8).reshape(pm.height,pm.width)
    return pixels, pm.x, pm.y


def verify_headings(folder, page, design):
    face = ET.parse(folder/"face.svg").getroot()
    reference, hashes, marked = heading_sheet(face,design)
    edition = json.loads((folder/"edition.json").read_text(encoding="utf-8"))
    if (marked or "heading_sha256" in edition) and hashes != edition.get("heading_sha256"):
        raise ValueError("标题的轮廓或排印位置与制版记录不符")
    hub = layer(face,"pivot")
    cx,cy = float(hub.get("cx")),float(hub.get("cy"))
    radius = float(layer(face,"face-cut").get("r"))
    rect_mm = fitz.Rect(cx-radius,cy+9,cx+radius,cy+37)
    clip = rect_mm*(72/25.4)
    with fitz.open(stream=as_pdf(reference),filetype="pdf") as doc:
        expected, ox, oy = heading_bitmap(doc[0],clip)
    with fitz.open(stream=as_pdf((folder/"face.svg").read_bytes()),filetype="pdf") as doc:
        svg,_,_ = heading_bitmap(doc[0],clip)
    pdf,_,_ = heading_bitmap(page,clip)
    # Exclude graduation marks near the circular rim and compare each line separately.
    yy,xx = np.ogrid[:expected.shape[0],:expected.shape[1]]
    y = (yy+oy+.5)/DENSITY - cy
    x = (xx+ox+.5)/DENSITY - cx
    center = x*x+y*y < (radius-7)**2
    for name,band in (("主标题", y<27),("副标题", y>=27)):
        region = center & band
        want = (expected<160) & region
        if not np.any(want):
            raise ValueError(f"{name}没有可见的参考字形")
        expanded = np.asarray(Image.fromarray(want.astype(np.uint8)).filter(ImageFilter.MaxFilter(3)),dtype=bool)
        for media,ink in (("SVG",svg),("PDF",pdf)):
            got = (ink<160) & region
            near = np.asarray(Image.fromarray(got.astype(np.uint8)).filter(ImageFilter.MaxFilter(3)),dtype=bool)
            if np.any(want & ~near) or np.any(got & ~expanded):
                raise ValueError(f"{media} 的{name}可见墨迹与设计字形不符")
