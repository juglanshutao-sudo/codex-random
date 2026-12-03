"""Audit an exported job, independently of its generator. Units in mm. Requires PyMuPDF."""
import argparse
import csv
import json
from math import dist, isfinite
from pathlib import Path
from xml.etree import ElementTree as ET

import fitz

MM = 25.4 / 72
PDF_TOL = .002
SVG_TOL = .00002


def require(condition, message):
    if not condition:
        raise ValueError(message)


def intersection(a, b, c, d):
    dx, dy = b[0]-a[0], b[1]-a[1]
    ex, ey = d[0]-c[0], d[1]-c[1]
    det = dx*ey-dy*ex
    require(abs(det) > 1e-10, "degenerate intersection")
    t = ((c[0]-a[0])*ey-(c[1]-a[1])*ex)/det
    return (a[0]+t*dx, a[1]+t*dy)


def svg_lines(path):
    root = ET.parse(path).getroot()
    vx, vy, vw, vh = map(float, root.attrib["viewBox"].split())
    require(vx == vy == 0 and root.get("width") == f"{vw:g}mm" and root.get("height") == f"{vh:g}mm",
            "SVG viewBox and page dimensions must agree in millimetres")
    require(not any("transform" in el.attrib for el in root.iter()), "unsupported transformed SVG")
    result = {}
    for line in root.findall("{*}line"):
        a = tuple(float(line.get(k)) for k in ("x1", "y1"))
        b = tuple(float(line.get(k)) for k in ("x2", "y2"))
        require(line.get("id") not in result, "duplicate SVG line ID")
        result[line.get("id")] = a, b
    return result


def read_pdf_page(page):
    require(abs(page.rect.width*MM-210) < PDF_TOL and abs(page.rect.height*MM-297) < PDF_TOL, "PDF is not A4")
    unclipped, body, joins = [], [], [[], []]
    clip = None
    for path in page.get_drawings(extended=True):
        if path["type"] == "clip":
            require(clip is None, "unexpected additional PDF clipping path")
            clip = tuple(n*MM for n in path["scissor"])
            continue
        for op, *points in path["items"]:
            if op != "l":
                continue
            a, b = [tuple(v*MM for v in p) for p in points]
            if path["level"] == 0:
                unclipped.append((a,b))
            else:
                body.append((a,b))
                for side, x in enumerate([25,185]):
                    if abs((a[0]+b[0])/2 - x) < PDF_TOL and abs(b[0]-a[0]-6) < PDF_TOL:
                        require(abs(a[1]-b[1]) < PDF_TOL, "sloping join marker")
                        joins[side].append(a[1])
    for axis in (0,1):
        require(any(abs(abs(b[axis]-a[axis])-100) < PDF_TOL and abs(b[1-axis]-a[1-axis]) < PDF_TOL
                    for a,b in unclipped), "missing calibrated 100 mm PDF line")
    require(clip is not None and len(joins[0]) == len(joins[1]), "missing page clip or register pair")
    require(all(abs(l-r) < PDF_TOL for l,r in zip(sorted(joins[0]), sorted(joins[1]))), "join marks skew")
    return clip, body, sorted(joins[0])


def audit_pdf(path, wanted):
    joined = {key: [] for key in wanted}
    max_error = 0
    with fitz.open(path) as pdf:
        offset, prev_bottom = 0, None
        for i, page in enumerate(pdf):
            clip, lines, joins = read_pdf_page(page)
            require(len(joins) == int(i>0)+int(i+1<len(pdf)), "incorrect count of join marks")
            if i:
                offset += prev_bottom - joins[0]
            if i+1 < len(pdf):
                prev_bottom = joins[-1]
            for key, (a,b) in wanted.items():
                err = min(max(dist((c[0],c[1]+offset), a),dist((d[0],d[1]+offset), b)) for c,d in lines)
                require(err < PDF_TOL, f"unmatched PDF vector {key} on page {i+1}")
                max_error = max(max_error, err)
                require(clip[0] < min(a[0],b[0]) and max(a[0],b[0]) < clip[2], f"clipped laterally: {key}")
                lo, hi = sorted([a[1], b[1]])
                left, right = max(lo,clip[1]+offset), min(hi,clip[3]+offset)
                if left <= right:
                    joined[key].append((left,right))
        pages = len(pdf)
    for key, intervals in joined.items():
        lo, hi = sorted(p[1] for p in wanted[key])
        require(bool(intervals), f"PDF omits {key}")
        furthest = lo
        for a,b in sorted(intervals):
            require(a <= furthest + PDF_TOL, f"gap in tiled segment {key}")
            furthest = max(b,furthest)
        require(furthest >= hi-PDF_TOL, f"PDF ends early on {key}")
    return pages, max_error


def audit(folder):
    spec = json.loads((folder/"spec.json").read_text())
    vectors = svg_lines(folder/"template.svg")
    for key, axis in (("check-x",0), ("check-y",1)):
        a,b = vectors[key]
        require(abs(b[axis]-a[axis]-100) < SVG_TOL and a[1-axis] == b[1-axis], "SVG ruler error")
    strings, frets = spec["strings"], spec["frets"]
    zero = vectors[f"fret-{spec['neutral']}"]
    centre = vectors["centre"]
    require(abs(centre[0][0]-centre[1][0]) < SVG_TOL, "centreline not longitudinal")
    require(abs(zero[0][1]-zero[1][1]) < SVG_TOL, "neutral not perpendicular")
    origin = (centre[0][0], zero[0][1])
    max_error = 0
    rows_seen = set()
    octaves = {}
    with (folder/"measurements.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            s, k = int(row["string"]), int(row["fret"])
            require((s,k) not in rows_seen and 1<=s<=strings and 0<=k<=frets,"invalid/duplicate CSV row")
            rows_seen.add((s,k))
            n, b = vectors[f"string-{s}"]
            length = dist(n,b)
            p = intersection(n,b,*vectors[f"fret-{k}"])
            prior = intersection(n,b,*vectors[f"fret-{max(0,k-1)}"])
            reference = dict(scale_mm=length, x_mm=p[0]-origin[0], y_mm=p[1]-origin[1],
                             from_nut_mm=dist(n,p), remaining_mm=dist(p,b), from_previous_mm=dist(prior,p))
            errors = [abs(float(row[key])-v) for key,v in reference.items()]
            errors.append(abs(dist(p,b) - length/(2**(k/12))))
            if s in (1,strings):
                errors.append(abs(length - spec["treble" if s==1 else "bass"]))
                if k in (12,24):
                    octaves[f"S{s}/F{k}"] = round(dist(p,b), 6)
            if spec["bass"] == spec["treble"]:
                a,z = vectors[f"fret-{k}"]
                errors.append(abs(a[1]-z[1]))
            require(all(isfinite(v) for v in errors), 'non-finite measurement in export')
            max_error = max(max_error, *errors)
    require(len(rows_seen)==strings*(frets+1) and max_error < SVG_TOL,"CSV/SVG geometry mismatch")
    wanted = {k:v for k,v in vectors.items() if k.startswith(("fret-","string-","edge-"))
              or k in ("end","centre","bridge")}
    pages, pdf_error = audit_pdf(folder/"a4-tiles.pdf", wanted)
    return dict(strings=strings, frets=frets, rows=len(rows_seen), full_pdf_vectors=len(wanted), pdf_pages=pages,
                svg_csv_max_error_mm=max_error, pdf_svg_max_error_mm=pdf_error, remaining_mm=octaves)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(audit(parser.parse_args().directory), indent=2))
