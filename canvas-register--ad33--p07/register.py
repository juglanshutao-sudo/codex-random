"""Register ALTO rectangles against a IIIF Presentation 3 Canvas."""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from geometry import Mapping, Pending, number, size, vector

P3 = "http://iiif.io/api/presentation/3/context.json"
TG = "http://iiif.io/api/extension/text-granularity/context.json"
CONTEXT = [TG, P3]
ALTO = {f"http://www.loc.gov/standards/alto/ns-v{v}#" for v in (2, 3, 4)}
PAGE_FIELDS = {"canvas", "image", "alto", "page", "unit", "source", "px_per_unit",
               "crop", "resized", "mirror", "clockwise", "paint"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def uri(value):
    if not isinstance(value, str) or any(c.isspace() for c in value):
        raise Pending("expected absolute HTTP(S) identifier")
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc or parts.fragment:
        raise Pending("expected absolute HTTP(S) identifier without fragment")
    return value


def token(*keys):
    return hashlib.sha256(json.dumps(keys, ensure_ascii=False).encode()).hexdigest()


def painting_rectangle(target, canvas_id, canvas_size):
    """Resolve a whole Canvas or a single pixel Media Fragments selector."""
    whole_canvas = (0, 0, *canvas_size)
    if isinstance(target, str):
        source, separator, fragment = target.partition("#")
        if source != canvas_id:
            raise Pending("painting targets a different Canvas")
        if not separator:
            return whole_canvas
    elif isinstance(target, dict):
        if target.get("type") == "Canvas" and target.get("id") == canvas_id:
            return whole_canvas
        if target.get("type") != "SpecificResource" or set(target) - {"type", "id", "source", "selector"}:
            raise Pending("unsupported structured painting target")
        source = target.get("source")
        if isinstance(source, dict) and source.get("type") == "Canvas":
            source = source.get("id")
        if source != canvas_id:
            raise Pending("painting targets a different Canvas")
        if "selector" not in target:
            return whole_canvas
        selector = target["selector"]
        if (not isinstance(selector, dict) or selector.get("type") != "FragmentSelector"
                or set(selector) - {"type", "id", "value", "conformsTo"}):
            raise Pending("expected one unrefined painting FragmentSelector")
        if "conformsTo" in selector and selector["conformsTo"] not in (
            "http://www.w3.org/TR/media-frags/", "https://www.w3.org/TR/media-frags/"
        ):
            raise Pending("unsupported painting selector convention")
        fragment = selector.get("value")
    else:
        raise Pending("unsupported painting target")
    if not isinstance(fragment, str):
        raise Pending("expected painting fragment text")
    match = re.fullmatch(r"xywh=(?:pixel:)?(-?[0-9]+),(-?[0-9]+),([0-9]+),([0-9]+)", fragment)
    if not match:
        raise Pending("unsupported painting fragment")
    return tuple(map(int, match.groups()))


def painting(canvas, reg):
    canvas_size = size([canvas.get("width"), canvas.get("height")])
    if any(v.denominator != 1 for v in canvas_size):
        raise Pending("Canvas width and height must be integers")
    images = []
    if not isinstance(canvas.get("items"), list):
        raise Pending("missing Canvas painting pages")
    for page in canvas["items"]:
        if not isinstance(page, dict) or page.get("type") != "AnnotationPage":
            raise Pending("unrecognized painting AnnotationPage")
        if not isinstance(page.get("items"), list):
            raise Pending("external or invalid painting AnnotationPage")
        for anno in page["items"]:
            if not isinstance(anno, dict):
                raise Pending("invalid annotation in painting page")
            motives = anno.get("motivation")
            if isinstance(motives, str):
                motives = [motives]
            if not isinstance(motives, list) or not motives or not all(
                isinstance(m, str) and m for m in motives
            ):
                raise Pending("invalid annotation motivation")
            if "painting" in motives:
                images.append(anno)
    if len(images) != 1:
        raise Pending("expected one embedded painting annotation")
    body, target = images[0].get("body"), images[0].get("target")
    if not isinstance(body, dict) or body.get("type") != "Image" or body.get("id") != uri(reg.get("image")):
        raise Pending("painting Image does not match registration")
    actual = painting_rectangle(target, canvas["id"], canvas_size)
    if "paint" in reg and vector(reg["paint"], 4) != actual:
        raise Pending("paint disagrees with Manifest target")
    mapping = Mapping.create(reg, canvas_size, actual)
    if "width" in body or "height" in body:
        if size([body.get("width"), body.get("height")]) != mapping.rotated_size:
            raise Pending("rotated size disagrees with painting Image")
    return mapping


def read_ocr(reg, folder, mapping):
    if not isinstance(reg.get("alto"), str) or not isinstance(reg.get("page"), str):
        raise Pending("alto path and page ID required")
    root = ET.parse(folder/reg["alto"]).getroot()
    ns, sep, local = root.tag.rpartition("}")
    if not sep or local != "alto" or ns.lstrip("{") not in ALTO:
        raise Pending("expected ALTO v2, v3 or v4 namespace")
    prefix = ns+"}"
    unit = root.findtext(f"{prefix}Description/{prefix}MeasurementUnit")
    if unit != reg.get("unit") or unit not in ("pixel", "mm10", "inch1200"):
        raise Pending("missing, unsupported or inconsistent measurement unit")
    if unit != "pixel" and "px_per_unit" not in reg:
        raise Pending("physical unit needs explicit px_per_unit [x,y]")
    factors = size(reg.get("px_per_unit", [1, 1]))
    if unit == "pixel" and factors != (1, 1):
        raise Pending("pixel needs 1:1 ALTO/source correspondence")
    pages = [p for p in root.findall(f"{prefix}Layout/{prefix}Page") if p.get("ID") == reg["page"]]
    if len(pages) != 1:
        raise Pending("ALTO page ID missing or ambiguous")
    page = pages[0]
    w, h = size([page.get("WIDTH"), page.get("HEIGHT")])
    if (w*factors[0], h*factors[1]) != mapping.source:
        raise Pending("converted ALTO page size disagrees with source")
    if any(number(el.get("ROTATION", 0)) % 360 for el in page.iter()):
        raise Pending("ALTO specifies rotated layout; review geometry")
    return prefix, list(page.iter(prefix+"TextLine")), factors


def convert(canvas, reg, folder, base):
    unknown = sorted(set(reg)-PAGE_FIELDS)
    if unknown:
        raise Pending("unknown registration field(s): "+", ".join(unknown))
    mapping = painting(canvas, reg)
    prefix, lines, factor = read_ocr(reg, folder, mapping)
    cid = canvas["id"]
    stem = token(cid)
    aid = f"{base}/pages/{stem}.json"
    page = {"@context": CONTEXT, "id": aid, "type": "AnnotationPage", "items": []}
    records = []
    duplicate_check = Counter(line.get("ID") for line in lines)
    for index, line in enumerate(lines):
        lid = line.get("ID")
        row = {"index": index, "line": lid}
        records.append(row)
        try:
            if not lid or duplicate_check[lid] != 1:
                raise Pending("missing or duplicate ALTO line ID")
            rect = [number(line.get(attr))*factor[i % 2] for i, attr in enumerate(
                ("HPOS", "VPOS", "WIDTH", "HEIGHT"))]
            xywh, events = mapping.project(rect)
            row.update(xywh=xywh, events=events)
            if xywh is None:
                row["status"] = "omitted"
                continue
            words = []
            for child in line:
                if child.tag in (prefix+"String", prefix+"HYP"):
                    words.append(child.get("CONTENT", ""))
                elif child.tag == prefix+"SP":
                    words.append(" ")
            value = "".join(words)
            if not value.strip():
                raise Pending("missing transcription")
            annotation = {"id": f"{base}/a/{token(cid, lid)}", "type": "Annotation",
                          "motivation": "supplementing", "textGranularity": "line",
                          "body": {"type": "TextualBody", "value": value, "format": "text/plain"},
                          "target": cid+"#xywh="+",".join(map(str, xywh))}
            page["items"].append(annotation)
            row.update(status="written", annotation=annotation["id"])
        except Pending as exc:
            row.update(status="pending", reason=str(exc))
    return stem+".json", page, records


def by_id(items, key):
    if not isinstance(items, list):
        raise Pending(f"expected array of records with {key}")
    lookup = {}
    for item in items:
        if not isinstance(item, dict):
            raise Pending("expected object")
        ident = uri(item.get(key))
        if ident in lookup:
            raise Pending("duplicate identifier "+ident)
        lookup[ident] = item
    return lookup


def build(manifest_path, config_path, out):
    manifest, config = read_json(manifest_path), read_json(config_path)
    if not isinstance(manifest, dict) or manifest.get("type") != "Manifest":
        raise Pending("expected Presentation 3 Manifest")
    ctx = manifest.get("@context")
    if P3 != ctx and not (isinstance(ctx, list) and P3 in ctx):
        raise Pending("missing Presentation 3 context")
    uri(manifest.get("id"))
    if not isinstance(config, dict) or set(config) != {"base", "pages"}:
        raise Pending("registration must contain base and pages")
    base = uri(config["base"]).rstrip("/")
    if urlsplit(base).query:
        raise Pending("base cannot contain a query")
    canvases, regs = by_id(manifest.get("items"), "id"), by_id(config["pages"], "canvas")
    if any(canvas.get("type") != "Canvas" for canvas in canvases.values()):
        raise Pending("Manifest.items must contain Canvas records")
    if out.exists():
        raise Pending("output directory already exists; choose a fresh path")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as staging:
        stage = Path(staging)/"bundle"
        (stage/"pages").mkdir(parents=True)
        report = {"pages": [], "totals": {"written": 0, "omitted": 0, "pending_lines": 0, "pending_pages": 0}}
        totals = report["totals"]
        for cid in dict.fromkeys([*canvases, *regs]):
            item = {"canvas": cid}
            report["pages"].append(item)
            try:
                if cid not in canvases:
                    raise Pending("Canvas absent from Manifest")
                canvas = canvases[cid]
                links = canvas.get("annotations", [])
                if not isinstance(links, list) or any(not isinstance(link, dict) for link in links):
                    raise Pending("invalid Canvas annotations")
                generated_id = f"{base}/pages/{token(cid)}.json"
                links[:] = [link for link in links if link.get("id") != generated_id]
                if not links:
                    canvas.pop("annotations", None)
                if cid not in regs:
                    raise Pending("missing registration")
                filename, page, rows = convert(canvas, regs[cid], config_path.parent, base)
                canvas["annotations"] = links
                links.append({"id": page["id"], "type": "AnnotationPage"})
                write_json(stage/"pages"/filename, page)
                item.update(status="processed", file="pages/"+filename, lines=rows)
                counts = Counter(row["status"] for row in rows)
                for key in ("written", "omitted"):
                    totals[key] += counts[key]
                totals["pending_lines"] += counts["pending"]
            except (Pending, ET.ParseError, OSError) as exc:
                item.update(status="pending", reason=str(exc))
                totals["pending_pages"] += 1
        write_json(stage/"manifest.json", manifest)
        write_json(stage/"report.json", report)
        os.rename(stage, out)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("registration", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        totals = build(args.manifest, args.registration, args.out)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(totals))
    return 3 if totals["pending_pages"] or totals["pending_lines"] else 0


if __name__ == "__main__":
    sys.exit(main())
