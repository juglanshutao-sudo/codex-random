"""Preflight a canonical Tajima DST against a rectangular working envelope."""
import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import re
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

from dst_records import FormatError, decode
from envelope import SIDES, append_excursions, excess, mm20


PALETTE = ("#005b93", "#b64316", "#4e7625", "#a33875", "#4c56a1", "#007f78")


def tenths(value):
    """Read an operator dimension in mm on the machine's 0.1 mm grid."""
    try:
        if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]?0*)?|\.[0-9]0*)", value):
            raise ValueError
        number = Decimal(value)
        if number.copy_abs() > 100000:
            raise ValueError
        return int(number * 10)
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError("expected finite millimetres in 0.1 mm increments (±100000)")


def mm(point):
    return [value / 10 for value in point]


def bounds(points):
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def locate(point, origin20):
    return tuple(2*a + b for a, b in zip(point, origin20))


def placement_scenario(design, origin20, working):
    """Signed clearances come from the full travel envelope, including the origin."""
    placed = [2*v + origin20[i % 2] for i, v in enumerate(design)]
    gaps = [placed[0]-working[0], placed[1]-working[1], working[2]-placed[2], working[3]-placed[3]]
    return {"origin_mm": mm20(origin20), "placed_box_mm": mm20(placed),
            "edge_clearance_mm": dict(zip(SIDES, mm20(gaps))),
            "min_clearance_mm": min(gaps)/20,
            "geometry_status": "outside" if min(gaps) < 0 else "inside"}


def inspect(data, name, size, placement, margin, anchor="origin"):
    fields, records, tail = decode(data)
    width, height = size
    box = [-width + 2*margin, -height + 2*margin, width - 2*margin, height - 2*margin]
    spans = []
    blocks = []
    trace = []
    db = bounds([(0, 0), *(r.end for r in records)])
    target20 = tuple(2 * v for v in placement)
    center20 = (db[0]+db[2], db[1]+db[3])
    origins = {"origin": target20, "bounds-center": tuple(t-c for t, c in zip(target20, center20))}
    scenarios = {key: placement_scenario(db, pos, box) for key, pos in origins.items()}
    origin20 = origins[anchor]
    active = None
    counts = Counter()
    for r in records:
        start, end = locate(r.start, origin20), locate(r.end, origin20)
        departure, arrival = excess(start, box), excess(end, box)
        peak = [max(a, b) for a, b in zip(departure, arrival)]
        trace.append((r, start, end, peak))
        counts[r.command] += 1
        if any(peak):
            active = append_excursions(spans, active, r, start, end, box, departure, arrival)
        else:
            active = None
        if r.block > len(blocks):
            blocks.append({"block": r.block, "first_record": r.number, "counts": Counter(),
                           "sewn_mm": 0.0, "jump_mm": 0.0})
        block = blocks[-1]
        block["last_record"] = r.number
        block["counts"][r.command] += 1
        distance = math.dist(start, end)/20
        if r.command == "stitch":
            block["sewn_mm"] += distance
        elif r.command == "jump":
            block["jump_mm"] += distance
    for block in blocks:
        for key in ("sewn_mm", "jump_mm"):
            block[key] = round(block[key], 3)
    computed = {"+X": db[2], "-X": -db[0], "+Y": db[3], "-Y": -db[1],
                "CO": counts["color_change"]}
    notes = []
    if tail and tail != b'\x1a':
        notes.append(f"{len(tail)} trailing bytes after END (prefix {tail[:12].hex()})")
    for key, actual in computed.items():
        if key in fields:
            try:
                declared = int(fields[key][0])
            except ValueError:
                notes.append(f"header {key} is not an integer")
                continue
            if actual != declared:
                notes.append(f"header {key} declares {declared}, decoded {actual}")
    return ({
        "schema_version": 2, "file": name, "sha256": hashlib.sha256(data).hexdigest(),
        "header": fields, "notes": notes, "tail_bytes": len(tail),
        "coordinate_frame": "hoop centre (0,0), +X right +Y up, mm; closed rectangle",
        "hoop_size_mm": mm(size), "placement_mm": mm20(origin20), "margin_mm": margin/10,
        "anchor": anchor, "anchor_target_mm": mm(placement), "design_bounds_center_mm": mm20(center20),
        "placement_comparison": scenarios,
        "working_box_mm": [e/20 for e in box],
        "design_box_mm": mm(db), "placed_box_mm": scenarios[anchor]["placed_box_mm"],
        "record_count": len(records), "counts": counts, "blocks": blocks,
        "geometry_status": "outside" if spans else "inside",
        "outside_record_count": sum(any(row[3]) for row in trace),
        "excursions": spans,
    }, trace)


def write_csv(target, trace):
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("record", "byte_offset", "hex", "block", "command", "dx_mm", "dy_mm",
                         "from_x_mm", "from_y_mm", "to_x_mm", "to_y_mm",
                         *(f"{s}_excess_mm" for s in SIDES)))
        for r, start, end, peak in trace:
            writer.writerow((r.number, r.offset, r.raw, r.block, r.command,
                             *mm((r.end[0]-r.start[0], r.end[1]-r.start[1])),
                             *mm20(start), *mm20(end), *(v/20 for v in peak)))


def draw_svg(target, report, trace):
    w, h = report["hoop_size_mm"]
    b = report["placed_box_mm"]
    xmin, ymin, xmax, ymax = min(-w/2, b[0]), min(-h/2, b[1]), max(w/2, b[2]), max(h/2, b[3])
    pad = max(2, max(xmax-xmin, ymax-ymin)*0.035)
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                      viewBox=f"{xmin-pad:.12g} {-ymax-pad:.12g} {xmax-xmin+2*pad:.12g} {ymax-ymin+2*pad:.12g}")
    ET.SubElement(root, "title").text = "DST colour blocks and hoop travel"
    ET.SubElement(root, "desc").text = "Solid: sewn. Dashed: travel. Dots: sequin drops. Red rings: first excursion positions."
    ET.SubElement(root, "rect", x=f"{-w/2:.12g}", y=f"{-h/2:.12g}", width=f"{w:.12g}", height=f"{h:.12g}",
                  fill="#f7f6ef", stroke="#6e716d", **{"stroke-width": "0.35"})
    box = report["working_box_mm"]
    if report["margin_mm"]:
        ET.SubElement(root, "rect", x=f"{box[0]:.12g}", y=f"{-box[3]:.12g}",
                      width=f"{box[2]-box[0]:.12g}", height=f"{box[3]-box[1]:.12g}",
                      fill="none", stroke="#777", **{"stroke-dasharray": "1 1", "stroke-width": "0.2"})
    groups = {}
    # Consecutive segments of the same drawing mode share a path; every new
    # run starts with M so jumps can never bridge two sewn paths.
    run = []
    last_key = None

    def flush():
        if run:
            group, mode = last_key
            attrs = {"stroke-dasharray": "0.75 0.6", "opacity": "0.65"} if mode == "travel" else {}
            ET.SubElement(group, "path", d=" ".join(run), **attrs)
            run.clear()

    for r, start, end, _ in trace:
        if r.block not in groups:
            group = ET.SubElement(root, "g", id=f"block-{r.block}", fill="none",
                                  stroke=PALETTE[(r.block-1) % len(PALETTE)], **{"stroke-width":"0.25"})
            ET.SubElement(group, "title").text = f"Block {r.block}"
            groups[r.block] = group
        group = groups[r.block]
        if r.command == "sequin_eject":
            ET.SubElement(group, "circle", cx=f"{end[0]/20:.12g}", cy=f"{-end[1]/20:.12g}", r="0.6")
        if start == end:
            continue
        mode = "stitch" if r.command == "stitch" else "travel"
        if last_key != (group, mode):
            flush()
            last_key = group, mode
        if not run:
            run.append(f"M{start[0]/20:.12g},{-start[1]/20:.12g}")
        run.append(f"L{end[0]/20:.12g},{-end[1]/20:.12g}")
    flush()
    for event in report["excursions"]:
        point = event["first_position_mm"]
        marker = ET.SubElement(root, "circle", cx=str(point[0]), cy=str(-point[1]), r="0.85",
                               stroke="#b92223", fill="none", **{"stroke-width":"0.3"})
        ET.SubElement(marker, "title").text = f"Record {event['first_record']}, byte {event['first_byte']}"
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)


def publish(out, report, trace):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() or out.is_symlink():
        raise ValueError(f"output already exists: {out}")
    temp = Path(tempfile.mkdtemp(prefix=".dst-preflight-", dir=out.parent))
    try:
        (temp / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                                         encoding="utf-8")
        write_csv(temp / "records.csv", trace)
        draw_svg(temp / "paths.svg", report, trace)
        temp.rename(out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("file", type=Path)
    cli.add_argument("--hoop", nargs=2, type=tenths, metavar=("W_MM", "H_MM"), required=True)
    cli.add_argument("--place", nargs=2, type=tenths, default=(0, 0), metavar=("X_MM", "Y_MM"),
                     help="requested position of the selected anchor in hoop coordinates")
    cli.add_argument("--anchor", default="origin", choices=("origin", "bounds-center"),
                     help="place the DST origin (default) or centre of the full travel bounds")
    cli.add_argument("--margin", type=tenths, default=0, metavar="MM", help="inward clearance on each edge")
    cli.add_argument("--out", type=Path, required=True, help="new directory for report.json, records.csv and paths.svg")
    args = cli.parse_args(argv)
    if args.margin < 0 or min(args.hoop) <= 2*args.margin:
        cli.error("hoop dimensions must be positive and exceed twice the nonnegative margin")
    try:
        report, trace = inspect(args.file.read_bytes(), args.file.name, args.hoop, args.place, args.margin, args.anchor)
        publish(args.out, report, trace)
    except (OSError, FormatError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"{report['geometry_status'].upper()} | {report['record_count']} records | "
          f"{len(report['blocks'])} blocks | {report['outside_record_count']} records outside | {args.out}")
    print(f"Anchor {report['anchor']} at {report['anchor_target_mm']} mm | DST origin {report['placement_mm']} mm")
    for name, scenario in report["placement_comparison"].items():
        print(f"  {name:13s} {scenario['geometry_status']:7s}  minimum clearance {scenario['min_clearance_mm']:+g} mm")
    if report["excursions"]:
        hit = report["excursions"][0]
        print(f"First: #{hit['first_record']} @ byte {hit['first_byte']} ({hit['first_command']}), "
              f"t={hit['first_t']} at {hit['first_position_mm']} mm")
    for note in report["notes"]:
        print(f"note: {note}", file=sys.stderr)
    return 1 if report["excursions"] else 0


if __name__ == "__main__":
    sys.exit(main())
