"""Printable SVG, a movement ledger and checks against the original source input."""
from hashlib import sha256
import json
from math import dist, fsum
from pathlib import Path
from xml.etree import ElementTree as ET

from planner import measure, read_job

SVG = "http://www.w3.org/2000/svg"
INK = "http://www.inkscape.org/namespaces/inkscape"
ET.register_namespace("", SVG)
ET.register_namespace("inkscape", INK)


def object_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load_json(data):
    def reject(value):
        raise ValueError(f"nonfinite JSON constant: {value}")
    return json.loads(data, object_pairs_hook=object_pairs, parse_constant=reject)


def load_source(path):
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("input exceeds 32 MiB")
    data = path.read_bytes()
    return read_job(load_json(data)), sha256(data).hexdigest()


def numeric(x):
    return str(int(x)) if x.is_integer() else repr(x)


def svg_tree(job, route):
    w, h = map(numeric, job.page)
    root = ET.Element(f"{{{SVG}}}svg", {"version": "1.1", "width": w + "mm", "height": h + "mm",
                                       "viewBox": f"0 0 {w} {h}"})
    ET.SubElement(root, f"{{{SVG}}}title").text = job.title
    groups = []
    for k, layer in enumerate(job.layers, 1):
        groups.append(ET.SubElement(root, f"{{{SVG}}}g", {
            "id": "layer-" + layer.id, f"{{{INK}}}groupmode": "layer",
            f"{{{INK}}}label": f"{k} {layer.id}", "stroke": layer.color,
            "stroke-width": numeric(layer.width), "fill": "none", "stroke-linecap": "round",
            "stroke-linejoin": "round"}))
    for i, rev in route:
        s = job.strokes[i]
        samples = reversed(s.points) if rev else s.points
        ET.SubElement(groups[s.layer], f"{{{SVG}}}polyline", {
            "id": "stroke-" + s.id,
            "points": " ".join(f"{numeric(x)},{numeric(y)}" for x, y in samples)})
    return root


def ledger(job, route, method, digest):
    at = job.start
    before = [(i, False) for i in range(len(job.strokes))]
    baseline = measure(job, before)
    steps = []
    by_layer = []
    for layer in job.layers:
        by_layer.append({"layer": layer.id, "pen_up_mm": 0.0, "ink_mm": 0.0})
    for i, reverse in route:
        s = job.strokes[i]
        start, end = s.start(reverse), s.end(reverse)
        air = dist(at, start)
        ink = fsum(dist(a, b) for a, b in zip(s.points, s.points[1:]))
        steps.append({"stroke": s.id, "layer": job.layers[s.layer].id, "reversed": reverse, "locked": s.locked,
                      "travel_from": list(at), "entry": list(start), "exit": list(end), "points": len(s.points),
                      "pen_up_mm": air, "ink_mm": ink})
        by_layer[s.layer]["pen_up_mm"] += air
        by_layer[s.layer]["ink_mm"] += ink
        at = end
    parking = None
    if job.finish is not None:
        parking = {"from": list(at), "to": list(job.finish), "pen_up_mm": dist(at, job.finish)}
    after = measure(job, route)
    return {"format": "plot-route-ledger/1", "title": job.title, "source_sha256": digest, "solver": method,
            "baseline_mm": baseline, "optimized_mm": after, "saved_mm": baseline - after,
            "saved_percent": 100 * (baseline - after) / baseline if baseline else None,
            "ink_mm": fsum(s["ink_mm"] for s in steps), "layer_totals": by_layer, "steps": steps,
            "parking": parking}


def write_bundle(path, job, route, method, digest):
    root = svg_tree(job, route)
    ET.indent(root)
    ET.ElementTree(root).write(path / "plot.svg", encoding="utf-8", xml_declaration=True)
    report = ledger(job, route, method, digest)
    (path / "route.json").write_text(json.dumps(report, ensure_ascii=False, indent=2,
                                                allow_nan=False) + "\n", encoding="utf-8")
    return report


def signature(node):
    """Compare the complete SVG tree, ignoring insignificant indentation."""
    return (node.tag, node.attrib, (node.text or "").strip(), tuple(signature(c) for c in node))


def verified(path, job, digest):
    report = load_json((path / "route.json").read_bytes())
    if not isinstance(report, dict) or report.get("source_sha256") != digest:
        raise ValueError("ledger does not match this input file's SHA-256")
    steps = report.get("steps")
    if not isinstance(steps, list) or len(steps) != len(job.strokes):
        raise ValueError("wrong number of route steps")
    index = {s.id: i for i, s in enumerate(job.strokes)}
    seen, route = set(), []
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("stroke"), str):
            raise ValueError("invalid route step")
        i = index.get(step["stroke"])
        if i is None or i in seen:
            raise ValueError(f"missing or repeated stroke: {step['stroke']}")
        rev = step.get("reversed")
        if type(rev) is not bool or (rev and job.strokes[i].locked):
            raise ValueError(f"invalid direction: {step['stroke']}")
        if route and job.strokes[i].layer < job.strokes[route[-1][0]].layer:
            raise ValueError("a route crossed the declared layer order")
        seen.add(i)
        route.append((i, rev))
    method = report.get("solver")
    if method not in ("exact", "quick"):
        raise ValueError("unknown solver")
    expected = ledger(job, route, method, digest)
    # Comparing serialized values rejects forged booleans masquerading as 0 or 1.
    if json.dumps(report, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("movement ledger differs from measured source geometry")
    if report["saved_mm"] < -1e-8:
        raise ValueError("route exceeds the source-order baseline")
    root = ET.parse(path / "plot.svg").getroot()
    if signature(root) != signature(svg_tree(job, route)):
        raise ValueError("plot.svg differs from the verified pen layers, points or sequence")
    return report, route
