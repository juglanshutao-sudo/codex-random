"""Build an offline proof sheet from the candidate paths found by the matcher."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.svgPathPen import SVGPathPen


def ring_to_pen(points, pen):
    adapter = PointToSegmentPen(pen)
    adapter.beginPath()
    for point in points:
        adapter.addPoint((float(point.get("x")),float(point.get("y"))),point.get("type"))
    adapter.endPath()


def blend_ring(source, target, t):
    ring = ET.Element("contour")
    for left,right in zip(source,target):
        point = ET.SubElement(ring,"point")
        if left.get("type"):
            point.set("type",left.get("type"))
        for axis in ("x","y"):
            coordinate = (1-t)*float(left.get(axis))+t*float(right.get(axis))
            point.set(axis,str(int(coordinate)) if coordinate.is_integer() else repr(coordinate))
    return ring


def trace(ring):
    pen = SVGPathPen(None)
    ring_to_pen(ring,pen)
    return dict(d=pen.getCommands(),start=[float(ring[0].get(axis)) for axis in ("x","y")])


def proof_data(a,b,report):
    left,right = [list(ET.fromstring(raw).find("outline")) for raw in (a,b)]
    points = [(float(p.get("x")),float(p.get("y"))) for ring in left+right for p in ring]
    xs,ys = zip(*points)
    lo,hi = min(xs),max(ys)
    w,h = max(xs)-lo,hi-min(ys)
    span = max(w,h,1)
    pad = span*.13
    rows = []
    for row in report["rows"]:
        source = left[row["source"]]
        options = []
        for choice in row["choices"]:
            target = list(right[choice["target"]])
            shift = choice["shift"]
            ordered = target[shift:]+target[:shift]
            frames = [trace(blend_ring(source,ordered,k/10)) for k in range(11)]
            options.append({**choice,"frames":frames})
        rows.append({**row,"choices":options})
    return dict(glyph=report["glyph"],best=report["best_cost"],tolerance=report["tolerance"],
                view=[lo-pad,-hi-pad,w+2*pad,h+2*pad],span=span,
                left=[trace(ring) for ring in left],right=[trace(ring) for ring in right],rows=rows)


def review_html(a,b,report):
    if report["status"] == "incompatible":
        raise ValueError(report["reason"])
    data = json.dumps(proof_data(a,b,report),ensure_ascii=False,separators=(",",":"))
    # An embedded JSON script is raw HTML text, even when it has no JS MIME type.
    safe = data.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    template = Path(__file__).with_name("review.template.html").read_text(encoding="utf-8")
    return template.replace("__PROOF_JSON__",safe)
