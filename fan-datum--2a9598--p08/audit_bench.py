"""Read the printable checkpoints back from PDF points, without importing the layout code."""
import argparse
import csv
import json
from math import dist
from pathlib import Path

import fitz
from audit_artifacts import MM, PDF_TOL, intersection, read_pdf_page, require, svg_lines


def point_lines(page):
    for path in page.get_drawings(extended=True):
        if path["level"] == 0 and path["type"] == "s":
            for op, *points in path["items"]:
                if op == "l":
                    yield [tuple(v*MM for v in p) for p in points]


def digital_measures(folder):
    result = {}
    previous_join = None
    first_pdf = None
    prev_a = {}
    with fitz.open(folder/"a4-tiles.pdf") as pdf:
        for i, page in enumerate(pdf,1):
            clip, body, joins = read_pdf_page(page)
            if first_pdf is None:
                first_pdf = body
            for axis, name in enumerate("XY"):
                # Position identifies the two printed rulers independently of their lengths.
                marks = [(a,b) for a,b in point_lines(page)
                         if abs(a[0]-(96 if name=="X" else 14)) < PDF_TOL
                         and abs(a[1]-(22 if name=="X" else 66)) < PDF_TOL
                         and abs(a[1-axis]-b[1-axis]) < PDF_TOL and dist(a,b)>50]
                require(len(marks)==1, f"P{i}-{name} ambiguous or missing")
                result[f"P{i}-{name}"] = dist(*marks[0])

            for side,x in (("L",25),("R",185)):
                ticks = sorted((a[1],(a[0]+b[0])/2) for a,b in body
                               if abs((a[0]+b[0])/2-x)<PDF_TOL and abs(b[0]-a[0]-4)<PDF_TOL
                               and abs(b[1]-a[1])<PDF_TOL and clip[1] < a[1] < clip[3])
                require(len(ticks)==len(joins),f"missing visible witness on {i}/{side}")
                if i > 1:
                    # Measure A and B relative to the same registered seam centre.
                    after, xb = ticks[0]
                    before, xa = prev_a[side]
                    dy = previous_join-before + after-joins[0]
                    require(dy>0 and abs(xa-xb)<PDF_TOL, f"misaligned witnesses on join {i-1}")
                    result[f"J{i-1}-{side}"] = dist((0,0),(xa-xb,dy))
                if i < len(pdf):
                    prev_a[side] = ticks[-1]
            if i < len(pdf):
                previous_join=joins[-1]

    spec = json.loads((folder/"spec.json").read_text())
    svg = svg_lines(folder/"template.svg")

    def pdf_line(key):
        a,b = svg[key]
        score = lambda segment: max(dist(a,segment[0]),dist(b,segment[1]))
        found = min(first_pdf,key=score)
        require(score(found)<PDF_TOL,f"missing original PDF line {key}")
        return found

    for string in (1,spec["strings"]):
        n,b=pdf_line(f"string-{string}")
        for k in sorted({min(12,spec['frets']),min(24,spec['frets'])}):
            p=intersection(n,b,*pdf_line(f"fret-{k}"))
            result[f"S{string}-F{k}"] = dist(n,p)
        result[f"S{string}-B"] = dist(n,b)
    return result


def audit_bench(folder):
    values = digital_measures(folder)
    with (folder/"bench-check.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    require(len(rows)==len(values) and set(values)=={r["checkpoint"] for r in rows},"printed checklist keys differ")
    errors={r["checkpoint"]:abs(values[r["checkpoint"]]-float(r["target_mm"])) for r in rows}
    require(all(e < PDF_TOL for e in errors.values()), "paper dimension differs from checklist")
    return dict(checkpoints=len(values),max_error_mm=max(errors.values()),
                measured_from_pdf_mm={k:round(v,6) for k,v in values.items()})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(audit_bench(parser.parse_args().directory),indent=2))
