#!/usr/bin/env python3
"""Create a cut card, board-by-board account, cut-line evidence and full-size ring templates."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ringplan import allocate, debit, parse, PlanError, InventoryError, SearchLimit


def csvfile(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(columns.split())
        writer.writerows([[f"{v:.9f}" if type(v) is float else v for v in row] for row in rows])


def layout(rings, boards, kerf, assignment):
    batches, pieces, balances = [], [], []
    serial = {r: 0 for r in rings}
    for index, board in enumerate(boards):
        offset = board.trim
        for ring in rings:
            count = dict(assignment[ring]).get(index, 0)
            if not count:
                continue
            batch = f"{board.id}/{ring.id}"
            charged = debit(ring, count, kerf)/1000
            kx = kerf/math.cos(ring.angle)
            inset = (ring.long-ring.short)/2
            top, bottom = offset+kx, offset+kx+inset
            for position in range(count):
                a, b = (ring.short, ring.long) if position%2 else (ring.long, ring.short)
                serial[ring] += 1
                pieces.append([batch, board.id, ring.id, serial[ring], top, top+a, bottom, bottom+b])
                top, bottom = top+a+kx, bottom+b+kx
            batches.append([batch, board.id, ring.id, count, offset, offset+charged, charged,
                            ring.width, ring.height, count+1, kx, kerf])
            offset += charged
        used = offset-board.trim
        balances.append([board.id, board.species, board.length, board.trim, used,
                         board.length-board.trim-offset, board.trim])
    return batches, pieces, balances


def template(path, ring, index, total):
    radius = ring.outer_apothem/math.cos(ring.angle)
    page_width = max(172, math.ceil(2*radius+24))
    page_height = math.ceil(2*radius+64)
    cx, cy = page_width/2, 30+radius
    title_size = min(6, (page_width-60)/(len(ring.id)*1.15))
    footer_size = min(3.5, (page_width-83)/((len(ring.species)+19)*.9))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_width}mm" height="{page_height}mm" viewBox="0 0 {page_width} {page_height}">',
         f'<title>{ring.id} | Segment Ring Press | full-size assembly template</title>',
         '<style>text{font-family:DejaVu Sans,sans-serif;fill:#2b352f}.rule{stroke:#283c32;stroke-width:.25}.guide{fill:none;stroke:#a34026;stroke-width:.3;stroke-dasharray:2 1}</style>',
         f'<rect width="{page_width}" height="{page_height}" fill="white"/>',
         f'<text x="10" y="10" font-size="3" letter-spacing=".65">SEGMENT RING PRESS  /  ASSEMBLY</text>',
         f'<text x="10" y="20" font-size="{title_size:g}" font-weight="bold">{ring.id}</text>',
         f'<text x="{page_width-10}" y="19" text-anchor="end" font-size="3.4">LAYER {index:02} / {total:02}  ·  {ring.n} PCS</text>']
    for i, polygon in enumerate(ring.vertices(), 1):
        points = " ".join(f"{cx+x:.7f},{cy-y:.7f}" for x, y in polygon)
        fill = "#f4eddf" if i%2 else "#e3d0ae"
        s.append(f'<polygon id="piece-{i}" points="{points}" fill="{fill}" class="rule"/>')
    for i in (ring.outer, ring.inner):
        if i:
            s.append(f'<circle class="guide" cx="{cx}" cy="{cy}" r="{i}"/>')
    s.append(f'<path d="M{cx-2},{cy}h4 M{cx},{cy-2}v4" class="rule"/>')
    y = page_height-18
    s += [f'<path id="scale-50mm" d="M10,{y}h50 M10,{y-2}v4 M60,{y-2}v4" fill="none" class="rule"/>',
          f'<text x="10" y="{y+8}" font-size="3">50 mm  /  PRINT AT 100%</text>',
          f'<text x="{page_width-10}" y="{y}" text-anchor="end" font-size="{footer_size:g}">{ring.species}  ·  miter {math.degrees(ring.angle):.3f}°</text>',
          f'<text x="{page_width-10}" y="{y+8}" text-anchor="end" font-size="2.8">Dashed circles = turned profile</text>',
          '</svg>']
    path.write_text("\n".join(s)+"\n", encoding="utf-8")


def export(src, dest):
    data = json.loads(src.read_text(encoding="utf-8"))
    kerf, rings, boards = parse(data)
    assignment, visits = allocate(rings, boards, kerf)
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise PlanError(f"output is occupied: {dest}; choose an empty or new directory")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix=".ring-", dir=dest.parent) as tmp:
        stage = Path(tmp)
        csvfile(stage/"cut-list.csv",
                "layer ring species pieces finished_outer_r_mm finished_inner_r_mm height_mm allowance_mm phase_deg miter_from_square_deg long_mm short_mm strip_width_mm",
                ([i, r.id, r.species, r.n, r.outer, r.inner, r.height, r.allowance, r.phase,
                  math.degrees(r.angle), r.long, r.short, r.width] for i, r in enumerate(rings, 1)))
        batches, pieces, balances = layout(rings, boards, kerf, assignment)
        csvfile(stage/"batches.csv", "batch board ring count start_mm end_mm debit_mm rip_to_mm plane_to_mm angled_cuts kerf_run_mm square_crosscut_mm", batches)
        csvfile(stage/"piece-positions.csv", "batch board ring piece top_start_mm top_end_mm bottom_start_mm bottom_end_mm", pieces)
        csvfile(stage/"stock.csv", "board species length_mm trim_start_mm used_mm balance_mm trim_end_mm", balances)
        for index, ring in enumerate(rings, 1):
            template(stage/f"layer-{index:02}-{ring.id}.svg", ring, index, len(rings))
        # Rename only a complete packet. A nonempty existing directory is never replaced.
        stage.rename(dest)
    return f"{len(rings)} layers | {len(pieces)} segments | {len(batches)} batches | {visits} search nodes | {dest}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON with ring dimensions and measured boards, millimetres")
    parser.add_argument("output", type=Path, help="new or empty packet directory")
    args = parser.parse_args()
    try:
        print(export(args.plan, args.output))
    except (OSError, ValueError) as exc:
        code = 4 if isinstance(exc, SearchLimit) else 3 if isinstance(exc, InventoryError) else 2
        print(exc, file=sys.stderr)
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
