"""Translate the 200-unit Purple Pen geometry to local SVG paths."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def geometry(node):
    kind = node.tag
    points = [(p.get("x"), str(-float(p.get("y")))) for p in node.findall("point")]
    if not points:
        return ""
    style = 'fill="currentColor"' if kind.startswith("filled-") else (
        'fill="none" stroke="currentColor" stroke-width="{}" stroke-linecap="{}" stroke-linejoin="{}"'.format(
            node.get("thickness"), "butt" if node.get("ends") == "flat" else "round",
            "miter" if node.get("corners") == "sharp" else "round"))
    if "circle" in kind:
        x, y = points[0]
        return f'<circle cx="{x}" cy="{y}" r="{node.get("radius")}" {style}/>'
    vectors = [" ".join(point) for point in points]
    command = "C" if "bezier" in kind else "L"
    path = "M" + vectors[0] + command + " ".join(vectors[1:])
    if "polygon" in kind or kind.startswith("filled-"):
        path += "Z"
    return f'<path d="{path}" {style}/>'

symbols = {}
for node in ET.parse(sys.argv[1]).getroot().findall("symbol"):
    kind = node.get("kind")
    if kind not in "ACDEFGHZ" or node.get("standard") == "2004":
        continue
    symbols[node.get("id")] = dict(col=kind, en=node.findtext('name[@lang="en"]'),
        zh=node.findtext('name[@lang="zh-TW"]') or node.findtext('name[@lang="en"]'),
        g="".join(geometry(el) for el in node if el.tag not in ("name", "text")))
with open(sys.argv[2], "x") as out:
    out.write("const SYMBOLS = "+json.dumps(symbols,ensure_ascii=False,separators=(",",":"))+";\n")
