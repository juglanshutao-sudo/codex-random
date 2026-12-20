"""Independent P15 prepress measurement of downloaded source projects and sheets.

Usage: python measure.py <run_folder> --output <report.json>
Requires Python 3.10+ and PyMuPDF. Drawings use millimetres from the top-left.
No application code, preview geometry, screenshot, or example export is loaded.
"""
import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

import fitz


PT_TO_MM = 25.4 / 72
TOL_MM = 0.005
REFERENCE = Path(__file__).with_name("input.json")
STYLE = {
    "cut": ("#983d27", 0.45, []),
    "valley": ("#33576c", 0.32, [2, 1.25]),
    "mountain": ("#33576c", 0.32, [4, 1, 0.6, 1]),
    "ink": ("#8c887e", 0.19, []),
    "gauge": ("#282e28", 0.30, []),
}
LEGEND = {"cut": 76, "valley": 119, "mountain": 168, "ink": 227}
SVG = "{http://www.w3.org/2000/svg}"


def close(a, b):
    return len(a) == len(b) and all(abs(x - y) <= TOL_MM for x, y in zip(a, b))


def numbers(value):
    return [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", value)]


def short(values):
    return [round(v, 5) + 0.0 for v in values]


def expected(project):
    segments = {}
    cursor, spine = 0, 210 / 2
    for i, building in enumerate(sorted(project["buildings"], key=lambda b: b["x"]), 1):
        left, width, height, depth = [building[k] for k in ("x", "w", "h", "d")]
        right = left + width
        back, ridge, foot = spine - height, spine - height + depth, spine + depth
        segments[f"spine_{i}"] = ("valley", [cursor, spine, left, spine])
        for side, x in [("left", left), ("right", right)]:
            segments[f"building_{i}_{side}_cut"] = ("cut", [x, back, x, foot])
        for label, y, kind in [("back", back, "valley"), ("ridge", ridge, "mountain"), ("foot", foot, "valley")]:
            segments[f"building_{i}_{label}"] = (kind, [left, y, right, y])
        cursor = right
    segments[f"spine_{len(project['buildings']) + 1}"] = ("valley", [cursor, spine, 297, spine])
    segments["gauge_50mm"] = ("gauge", [12, 200, 62, 200])
    for side, x in [("left", 12), ("right", 62)]:
        segments[f"gauge_{side}_tick"] = ("gauge", [x, 198, x, 202])
    for kind, x in LEGEND.items():
        segments[f"legend_{kind}"] = (kind, [x, 194, x + 12, 194])
    return segments


def stroke(color, width, dash, phase, points, tag=None):
    kind = next((k for k, (rgb, w, d) in STYLE.items()
                 if rgb == color and abs(width - w) <= TOL_MM and close(dash, d) and abs(phase) <= TOL_MM), "unknown")
    return {"kind": kind, "style": (color, round(width, 5), tuple(short(dash)), round(phase, 5)),
            "points": points, "tag": tag}


def pdf_data(path):
    with fitz.open(path) as doc:
        page = doc[0]
        attrs = {"pages": len(doc), "rotation_deg": page.rotation,
                 "media_box_pt": list(page.mediabox), "crop_box_pt": list(page.cropbox),
                 "page_mm": short([page.rect.width * PT_TO_MM, page.rect.height * PT_TO_MM])}
        # Extraction is a separate observation. A title emitted as outlines or an
        # image would require a visual inspection for confirmation of its glyphs.
        header = fitz.Rect(0, 0, page.rect.width, 16 / PT_TO_MM)
        attrs["top_text_extracted"] = page.get_textbox(header).strip()
        attrs["metadata_title"] = doc.metadata["title"]
        attrs["header_images"] = [
            {"pixels": [img["width"], img["height"]], "bits_per_component": img["bpc"],
             "bounds_mm": short(v * PT_TO_MM for v in img["bbox"])}
            for img in page.get_image_info() if header.contains(fitz.Rect(img["bbox"]))]
        strokes = []
        for drawing in page.get_drawings():
            if drawing["type"] not in ("s", "fs"):
                continue
            rgb = "#" + "".join(f"{round(c * 255):02x}" for c in drawing["color"])
            dash, phase = drawing["dashes"].split("]")
            items = drawing["items"]
            points = None
            if len(items) == 1 and items[0][0] == "l":
                points = [v * PT_TO_MM for point in items[0][1:3] for v in point]
            strokes.append(stroke(rgb, drawing["width"] * PT_TO_MM, [n * PT_TO_MM for n in numbers(dash)],
                                  float(phase) * PT_TO_MM, points))
    return attrs, strokes


def svg_data(path):
    root = ET.parse(path).getroot()
    dims = [root.get(k, "") for k in ("width", "height")]
    if any(not re.fullmatch(r"\d+(?:\.\d+)?mm", v) for v in dims):
        raise ValueError(f"Unspecified physical SVG size {dims}")
    page = [float(v[:-2]) for v in dims]
    x0, y0, w, h = numbers(root.attrib["viewBox"])
    sx, sy = page[0] / w, page[1] / h
    if abs(sx - sy) > 1e-7 or any(el.get("transform") for el in root.iter()):
        raise ValueError("SVG transform requires coordinate normalization")
    strokes = []
    for el in root.iter():
        if not el.get("stroke") or el.get("stroke") == "none":
            continue
        points = None
        if el.tag == SVG + "polyline":
            xy = numbers(el.attrib["points"])
        elif el.tag == SVG + "line":
            xy = [float(el.attrib[k]) for k in ("x1", "y1", "x2", "y2")]
        else:
            xy = []
        if len(xy) == 4:
            points = [(xy[0] - x0) * sx, (xy[1] - y0) * sy, (xy[2] - x0) * sx, (xy[3] - y0) * sy]
        strokes.append(stroke(el.attrib["stroke"].lower(), float(el.get("stroke-width", "1")) * sx,
                              [d * sx for d in numbers(el.get("stroke-dasharray", ""))],
                              float(el.get("stroke-dashoffset", "0")) * sx, points, el.get("data-kind")))
    attrs = {"page_mm": page, "viewBox": [x0, y0, w, h], "title_element": root.findtext(SVG + "title"),
             "top_text_extracted": " ".join("".join(el.itertext()) for el in root.iter(SVG + "text")
                                              if el.get("y") and float(el.get("y")) * sy < 16)}
    return attrs, strokes


def measure(attrs, strokes, layout):
    issues = []
    if not close(attrs["page_mm"], [297, 210]):
        issues.append("Page does not measure 297 by 210 mm.")
    if "pages" in attrs and (attrs["pages"] != 1 or attrs["rotation_deg"] != 0 or
                             not close(attrs["media_box_pt"], attrs["crop_box_pt"])):
        issues.append("Unexpected PDF page count, rotation, or clipping box.")

    found, style_counts = {}, defaultdict(Counter)
    unmatched = []
    for line in strokes:
        kind, points = line["kind"], line["points"]
        style_counts[kind][line["style"]] += 1
        feature = None
        if points is not None:
            for name, (required_kind, coords) in layout.items():
                if kind == required_kind and (close(points, coords) or close(points[2:] + points[:2], coords)):
                    feature = name
                    break
        if feature:
            if feature in found:
                issues.append(f"Duplicate {feature}")
            coords = points if close(points, layout[feature][1]) else points[2:] + points[:2]
            found[feature] = short(coords)
        elif kind != "ink":
            unmatched.append({"kind": kind, "xyxy_mm": short(points) if points else None})
        if line["tag"] is not None:
            expected_tag = "sample-" + kind if feature and feature.startswith("legend_") else kind
            if line["tag"] != expected_tag:
                issues.append(f"SVG {line['tag']} tag differs from visible stroke {expected_tag}.")
    missing = sorted(layout.keys() - found.keys())
    if missing or unmatched:
        issues.append(f"Missing {missing}. Unmatched manufacturing strokes {unmatched}.")
    decor = sum(style_counts["ink"].values()) - int("legend_ink" in found)
    if decor < 1:
        issues.append("No decorative architectural ink.")
    attrs["stroke_styles"] = {
        k: [{"color": color, "width_mm": width, "dash_mm": list(dash), "phase_mm": phase, "paths": n}
            for (color, width, dash, phase), n in values.items()] for k, values in style_counts.items()}
    attrs["decorative_ink_paths_excluding_legend"] = decor
    attrs["feature_xyxy_mm"] = found
    for name, label in [("spine_2", "paper_bridge_mm"), ("gauge_50mm", "calibration_line_mm")]:
        if name in found:
            xy = found[name]
            attrs[label] = round(math.dist(xy[:2], xy[2:]), 5)
    attrs["issues"] = issues
    return attrs


def compare(a, b):
    first, second = a["feature_xyxy_mm"], b["feature_xyxy_mm"]
    keys = set(first) & set(second)
    maximum = max((max(abs(x - y) for x, y in zip(first[k], second[k])) for k in keys), default=None)
    count = a["decorative_ink_paths_excluding_legend"] == b["decorative_ink_paths_excluding_legend"]
    return {"matched_features": len(keys), "max_coordinate_delta_mm": round(maximum, 5) if maximum is not None else None,
            "decorative_path_count_equal": count,
            "pass": set(first) == set(second) and maximum is not None and maximum <= TOL_MM and count}


def evaluate(folder):
    results = {}
    projects = {}
    fixture = json.loads(REFERENCE.read_bytes())
    for step in ["before", "reopened"]:
        d = folder / step
        paths = [d / n for n in ["street.fold.json", "sheet.pdf", "sheet.svg"]]
        project = json.loads(paths[0].read_bytes())
        projects[step] = project
        layout = expected(project)
        fixture_ok = project == fixture
        result = {"sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  "input_design": project, "tide_ledger_fixture_matches": fixture_ok,
                  "expected_feature_xyxy_mm": {k: v[1] for k, v in layout.items()}}
        for fmt, reader, p in [("pdf", pdf_data, paths[1]), ("svg", svg_data, paths[2])]:
            result[fmt] = measure(*reader(p), layout)
        result["pdf_vs_svg"] = compare(result["pdf"], result["svg"])
        results[step] = result
    before, reopened = results["before"], results["reopened"]
    pairs = {fmt: compare(before[fmt], reopened[fmt]) for fmt in ["pdf", "svg"]}
    pass_geometry = all(r["tide_ledger_fixture_matches"] and r["pdf_vs_svg"]["pass"] and
                        not (r["pdf"]["issues"] or r["svg"]["issues"]) for r in results.values())
    same_project = projects["before"] == projects["reopened"]
    return {"measurement": "P15 Tide Ledger physical sheet geometry", "run": folder.name,
            "origin": "top left", "linear_tolerance_mm": TOL_MM, "pdf_parser": "PyMuPDF " + fitz.VersionBind,
            "svg_parser": "xml.etree.ElementTree", "geometry_pass": pass_geometry and same_project and
            all(item["pass"] for item in pairs.values()), "before_vs_reopened": pairs,
            "saved_project_values_equal": same_project, "byte_equal_before_reopened":
            {k: v == reopened["sha256"][k] for k, v in before["sha256"].items()},
            "exports": results}


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("run_folder", type=Path)
    arg.add_argument("--output", type=Path, required=True)
    args = arg.parse_args()
    report = evaluate(args.run_folder)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{report['run']}: geometry {'PASS' if report['geometry_pass'] else 'FAIL'} ({args.output})")
    raise SystemExit(0 if report["geometry_pass"] else 1)
