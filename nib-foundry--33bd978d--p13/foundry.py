"""Outline a fixed-orientation flat nib swept along piecewise linear centerlines."""
import itertools
import math
import re
from xml.sax.saxutils import escape

from osgeo import ogr

ENDINGS = ("cut", "entry", "exit", "both")
MAX_POINTS = 4000
THICKNESS = 0.12


def number(value, lo, hi, name):
    if type(value) not in (int, float) or not lo <= value <= hi:
        raise ValueError(f"{name} must be a finite number from {lo} to {hi}")
    return value


def label(value, name):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 80 or any(not c.isprintable() or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ValueError(f"{name} must be 1–80 printable characters")
    return value


def validate(doc):
    if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] != 1:
        raise ValueError("Expected a version 1 nib document")
    label(doc.get("title"), "title")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(doc.get("ink", ""))):
        raise ValueError("ink must be a six-digit hex color")
    size = doc.get("size")
    if not isinstance(size, list) or len(size) != 2:
        raise ValueError("size needs two dimensions")
    w, h = [number(n, 10, 4000, "dimension") for n in size]
    lines = doc.get("strokes")
    if not isinstance(lines, list) or len(lines) > 128:
        raise ValueError("Provide up to 128 strokes")
    count = 0
    for stroke in lines:
        if not isinstance(stroke, dict):
            raise ValueError("Each stroke must be an object")
        label(stroke.get("name"), "stroke name")
        number(stroke.get("width"), 2, 64, "nib width")
        number(stroke.get("angle"), -90, 90, "nib angle")
        if stroke.get("ending") not in ENDINGS:
            raise ValueError("ending must be cut, entry, exit or both")
        points = stroke.get("points")
        if not isinstance(points, list) or not points:
            raise ValueError("Each stroke needs at least one point")
        count += len(points)
        if count > MAX_POINTS:
            raise ValueError(f"Document exceeds {MAX_POINTS} centerline points")
        for point in points:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("A point must be an [x,y] pair")
            number(point[0], 0, w, "x")
            number(point[1], 0, h, "y")


def footprint(x, y, width, angle, scale):
    c, s = math.cos(angle), math.sin(angle)
    a, b = width * scale / 2, width * scale * THICKNESS / 2
    return [(x + u*c - v*s, y + u*s + v*c) for u, v in [(-a,-b), (a,-b), (a,b), (-a,b)]]


def convex_hull(points):
    # Monotone chain removes duplicates and collinear interior points.
    pts = sorted(set(points))

    def half(seq):
        result = []
        for p in seq:
            while len(result) >= 2:
                a, b = result[-2:]
                if (b[0]-a[0]) * (p[1]-a[1]) > (b[1]-a[1]) * (p[0]-a[0]):
                    break
                result.pop()
            result.append(p)
        return result

    vertices = half(pts)[:-1] + half(reversed(pts))[:-1]
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in vertices:
        ring.AddPoint_2D(x, y)
    ring.CloseRings()
    polygon = ogr.Geometry(ogr.wkbPolygon)
    polygon.AddGeometry(ring)
    return polygon


def stations(stroke):
    # Match the six-decimal SVG coordinate precision before accumulating lengths.
    snapped = ((round(x, 6), round(y, 6)) for x, y in stroke["points"])
    points = [p for p, _ in itertools.groupby(snapped)]
    if len(points) == 1:
        yield (*points[0], 1)
        return
    distances = [0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1] + math.dist(a, b))
    end = distances[-1]
    ramp = min(stroke["width"] * 1.5, end/2)
    entry = stroke["ending"] in ("both", "entry")
    exit_ = stroke["ending"] in ("both", "exit")
    breaks = sorted(set(([ramp] if entry else []) + ([end-ramp] if exit_ else [])))
    for i, (a, b) in enumerate(zip(points, points[1:])):
        left, right = distances[i:i+2]
        sample = ([left] if i == 0 else []) + [t for t in breaks if left < t < right] + [right]
        for t in sample:
            f = (t-left)/(right-left)
            scale = min(1, t/ramp if entry else 1, (end-t)/ramp if exit_ else 1)
            yield a[0] + f*(b[0]-a[0]), a[1] + f*(b[1]-a[1]), max(0, scale)


def silhouette(doc):
    validate(doc)
    if not doc["strokes"]:
        return ogr.Geometry(ogr.wkbPolygon)
    pieces = ogr.Geometry(ogr.wkbMultiPolygon)
    for stroke in doc["strokes"]:
        angle = math.radians(stroke["angle"])
        patches = [footprint(x, y, stroke["width"], angle, scale) for x,y,scale in stations(stroke)]
        for p, q in zip(patches, patches[1:] or patches):
            pieces.AddGeometry(convex_hull(p+q))
    union = pieces.UnionCascaded()
    if union is None or union.IsEmpty() or not union.IsValid():
        raise ValueError("Failed to form a valid outline")
    w, h = doc["size"]
    xmin, xmax, ymin, ymax = union.GetEnvelope()
    if xmin >= 0 and ymin >= 0 and xmax <= w and ymax <= h:
        return union
    paper = convex_hull([(0,0), (w,0), (w,h), (0,h)])
    clipped = union.Intersection(paper)
    if clipped.GetGeometryName() in ("POLYGON", "MULTIPOLYGON"):
        return clipped
    # A boundary can also touch the construction in a line or isolated point.
    polygons = ogr.Geometry(ogr.wkbMultiPolygon)
    def collect(item):
        if item.GetGeometryName() == "POLYGON":
            polygons.AddGeometry(item)
        elif item.GetGeometryName() in ("MULTIPOLYGON", "GEOMETRYCOLLECTION"):
            for child in item:
                collect(child)
    collect(clipped)
    return polygons


def fmt(x):
    return f"{x:.6f}".rstrip("0").rstrip(".") or "0"


def path_data(shape):
    polys = [shape] if shape.GetGeometryName() == "POLYGON" else list(shape)
    rings = []
    for polygon in polys:
        for ring in polygon:
            pts = ring.GetPoints()[:-1]
            rings.append("M" + "L".join(" ".join(map(fmt, pt[:2])) for pt in pts) + "Z")
    return "".join(rings)


def artwork(doc, shape):
    w, h = doc["size"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">'
            f'<title>{escape(doc["title"])}</title><path fill="{doc["ink"]}" fill-rule="evenodd" '
            f'd="{path_data(shape)}"/></svg>\n')


def proof(doc, shape):
    title = escape(doc["title"])
    path = path_data(shape)
    w, h = doc["size"]
    total = len(doc["strokes"])
    points = sum(len(s["points"]) for s in doc["strokes"])
    thumb = " ".join(str(n) for n in (0, 0, w, h))
    outlines = "".join('<polyline points="' + " ".join(f"{fmt(x)},{fmt(y)}" for x,y in s["points"])
                       + '" fill="none" stroke="#b64029" stroke-width="1.2"/>' for s in doc["strokes"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="648" viewBox="0 0 960 648">
<title>Press proof · {title}</title><rect width="960" height="648" fill="#f5f0df"/>
<g fill="#22261f" font-family="DejaVu Sans,sans-serif">
<text x="44" y="46" font-size="14" letter-spacing="2">NIB FOUNDRY  /  PRESS PROOF</text>
<text x="44" y="99" font-family="DejaVu Serif,serif" font-size="38" textLength="{min(860, max(40,len(doc['title'])*22))}" lengthAdjust="spacingAndGlyphs">{title}</text>
<path d="M44 124H916 M44 432H916 M44 589H916" fill="none" stroke="#aea68f"/>
<svg x="56" y="140" width="848" height="278" viewBox="{thumb}"><path fill="{doc['ink']}" fill-rule="evenodd" d="{path}"/></svg>
<text x="44" y="468" font-size="13" letter-spacing="2">CENTERLINE</text>
<svg x="44" y="476" width="532" height="105" viewBox="{thumb}"><path fill="#dcd4c3" fill-rule="evenodd" d="{path}"/>{outlines}</svg>
<text x="620" y="470" font-size="13" letter-spacing="2">IMPRESSION</text>
<text x="620" y="504" font-size="18">{total} strokes · {points} points</text>
<text x="620" y="537" font-size="16">{shape.GetArea():,.1f} square units</text>
<text x="44" y="621" font-size="12" letter-spacing="1">FLAT NIB  /  CONTACT THICKNESS 12%</text>
<text x="916" y="621" text-anchor="end" font-size="12">1 / 1</text></g></svg>\n'''
