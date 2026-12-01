#!/usr/bin/env python3
"""Print one assembly ring as an A4 PDF with overlapping registration marks."""
import argparse
import json
import math
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ringplan import parse, PlanError

PAGE = (210, 297)
LEFT, BOTTOM, WIDTH, HEIGHT, OVERLAP = 12, 27, 186, 242, 10
PT = 72/25.4


def pages_for(ring):
    # A two-millimetre margin around the circumscribed rough blank.
    size = 2*ring.outer_apothem/math.cos(ring.angle) + 4
    def count(side):
        return max(1, math.ceil((size-OVERLAP)/(side-OVERLAP)))
    return count(WIDTH), count(HEIGHT)


def line(x1, y1, x2, y2):
    return f"{x1:.6f} {y1:.6f} m {x2:.6f} {y2:.6f} l S"


def label(x, y, height, value):
    value = value.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
    return f"BT /F1 {height} Tf 1 0 0 1 {x:.4f} {y:.4f} Tm ({value}) Tj ET"


def circle(x, y, radius):
    # Use 16 arcs to keep curvature deviation below 0.000001 mm for typical bowls.
    parts = [f"{x+radius:.7f} {y:.7f} m"]
    steps = 16
    k = 4/3*math.tan(math.pi/(2*steps))
    for i in range(steps):
        a,b = 2*math.pi*i/steps, 2*math.pi*(i+1)/steps
        ax,ay,bx,by = math.cos(a),math.sin(a),math.cos(b),math.sin(b)
        pts = (ax-k*ay,ay+k*ax,bx+k*by,by-k*bx,bx,by)
        parts.append(" ".join(f"{(x if j%2 == 0 else y)+radius*t:.7f}" for j,t in enumerate(pts))+" c")
    return " ".join(parts)+" h S"


def content(ring, columns, rows, col, row):
    gx = WIDTH + (columns-1)*(WIDTH-OVERLAP)
    gy = HEIGHT + (rows-1)*(HEIGHT-OVERLAP)
    cx = LEFT + gx/2 - col*(WIDTH-OVERLAP)
    cy = BOTTOM + gy/2 - (rows-1-row)*(HEIGHT-OVERLAP)
    right, top = LEFT+WIDTH, BOTTOM+HEIGHT
    ops = [f"{PT:.12f} 0 0 {PT:.12f} 0 0 cm",
           "0.14 0.20 0.17 rg 0.14 0.20 0.17 RG",
           label(LEFT,284,4.4,f"SEGMENT RING PRESS   /   {ring.id}"),
           label(LEFT,276.5,3.2,f"ROW {row+1}/{rows}    COLUMN {col+1}/{columns}      |      {ring.n} pieces    {ring.species}"),
           "q",f"{LEFT} {BOTTOM} {WIDTH} {HEIGHT} re W n","0.22 w 1 j"]
    for i, p in enumerate(ring.vertices()):
        points = [f"{cx+x:.7f} {cy+y:.7f} {'m' if j == 0 else 'l'}" for j,(x,y) in enumerate(p)]
        ops.extend(["0.97 0.94 0.88 rg" if i%2 == 0 else "0.91 0.84 0.72 rg"," ".join(points)+" h B"])
    ops.extend(["0.60 0.23 0.13 RG [2 1] 0 d"])
    for radius in (ring.outer,ring.inner):
        if radius > 0:
            ops.append(circle(cx, cy, radius))
    ops.extend(["[] 0 d","0.14 0.20 0.17 RG",line(cx-2,cy,cx+2,cy),line(cx,cy-2,cx,cy+2),"Q"])
    marks = []
    if col:
        marks.extend((LEFT+OVERLAP/2, y) for y in (BOTTOM+32,top-32))
    if col+1 < columns:
        marks.extend((right-OVERLAP/2, y) for y in (BOTTOM+32,top-32))
    if row:
        marks.extend((x,top-OVERLAP/2) for x in (LEFT+32,right-32))
    if row+1 < rows:
        marks.extend((x,BOTTOM+OVERLAP/2) for x in (LEFT+32,right-32))
    for x,y in marks:
        # A white halo gives the registration marks contrast when crossed by the ring.
        cross = [line(x-2.7,y,x+2.7,y),line(x,y-2.7,x,y+2.7)]
        ops.extend(["1 G 0.8 w",*cross,"0 G 0.25 w",*cross])
    ops.extend(["0 G 0 g 0.22 w",line(LEFT,17,LEFT+50,17),line(LEFT,15,LEFT,19),line(LEFT+50,15,LEFT+50,19),
                label(LEFT,10,3,"50 mm   /   print at 100%"),
                label(77,17,3,"Align matching crosses with 10 mm overlap."),
                label(77,11,3,"Solid edges = rough blank. Dashed circles = turned profile.")])
    return ("\n".join(ops)+"\n").encode("ascii")


def make_pdf(ring):
    columns, rows = pages_for(ring)
    if columns*rows > 100:
        raise PlanError(f"{columns} x {rows} tiles exceeds the 100-page A4 limit; use the full-size SVG")
    pages = list(range(4, 4 + 2*columns*rows, 2))
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(f'{p} 0 R' for p in pages)}] >>".encode(),
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for row in range(rows):
        for col in range(columns):
            stream = content(ring, columns, rows, col, row)
            objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE[0]*PT:.9f} {PAGE[1]*PT:.9f}] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects)+2} 0 R >>".encode())
            objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"endstream")
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(pdf)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("layer")
    p.add_argument("output",type=Path,help="new .pdf path")
    a = p.parse_args()
    try:
        _, rings, _ = parse(json.loads(a.plan.read_text(encoding="utf-8")))
        ring = next((r for r in rings if r.id == a.layer),None)
        if ring is None:
            raise PlanError(f"unknown layer {a.layer}")
        data = make_pdf(ring)
        with TemporaryDirectory(dir=a.output.parent) as directory:
            stage = Path(directory)/"sheet.pdf"
            stage.write_bytes(data)
            os.link(stage, a.output)  # publish a complete file, without overwriting an existing PDF
        cols, rows = pages_for(ring)
        print(f"{ring.id}: {cols} columns x {rows} rows | A4 actual size | {a.output}")
    except (OSError, ValueError) as exc:
        print(exc,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
