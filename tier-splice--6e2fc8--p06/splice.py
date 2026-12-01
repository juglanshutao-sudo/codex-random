#!/usr/bin/env python3
"""Join ELAN annotation excerpts on an integer millisecond timeline."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import xml.etree.ElementTree as ET

from metadata import Definitions
from timeline import project


class Problem(ValueError):
    def __init__(self, code, message, **context):
        super().__init__(message)
        self.record = {"code": code, "message": message, **context}


def check(condition, code, message, **context):
    if not condition:
        raise Problem(code, message, **context)


def keyed(elements, attribute):
    result = {}
    for item in elements:
        key = item.get(attribute)
        check(key and key not in result, "invalid-id", f"Missing or repeated {attribute}", value=key)
        result[key] = item
    return result


def only_keys(item, allowed, which):
    extra = item.keys() - set(allowed)
    check(not extra, "unsupported-field", f"Unsupported field in {which}", fields=sorted(extra))


@dataclass
class Mark:
    tier: str
    local: str
    value: str
    span: tuple
    parent: str | None
    slots: tuple
    attrs: dict


def parse_source(data, selector):
    doc = ET.fromstring(data)
    check(doc.tag == "ANNOTATION_DOCUMENT" and doc.get("VERSION") in ("2.8", "3.0"),
          "eaf-version", "Expected an EAF 2.8 or 3.0 ANNOTATION_DOCUMENT")
    header = doc.find("HEADER")
    check(header is not None and header.get("TIME_UNITS", "milliseconds") == "milliseconds",
          "units", "Expected a millisecond HEADER")
    check(doc.find("TIME_ORDER") is not None, "time-order", "Missing TIME_ORDER")
    supported_tags = {"HEADER", "TIME_ORDER", "TIER", "LINGUISTIC_TYPE", "CONSTRAINT"}
    supported_tags.update({"LICENSE", "LOCALE", "LANGUAGE", "EXTERNAL_REF"})
    if selector is not None:
        supported_tags.update({"CONTROLLED_VOCABULARY", "LEXICON_REF", "REF_LINK_SET"})
    other = sorted({el.tag for el in doc} - supported_tags)
    check(not other, "unsupported-metadata", "Source has unsupported metadata", elements=other)
    slots = keyed(doc.findall("./TIME_ORDER/TIME_SLOT"), "TIME_SLOT_ID")
    tiers = keyed(doc.findall("TIER"), "TIER_ID")
    types = keyed(doc.findall("LINGUISTIC_TYPE"), "LINGUISTIC_TYPE_ID")
    metadata = {
        tag: keyed(doc.findall(tag), attr)
        for tag, attr in [("LOCALE", "LANGUAGE_CODE"), ("LANGUAGE", "LANG_ID"), ("EXTERNAL_REF", "EXT_REF_ID")]
    }
    keyed(doc.findall("./TIER/ANNOTATION/*"), "ANNOTATION_ID")
    selected = set(tiers) if selector is None else set(selector)
    check(selected <= tiers.keys(), "unknown-tier", "Requested tiers absent from this source",
          missing=sorted(selected - tiers.keys()), available=list(tiers))
    pending = list(selected)
    while pending:
        name = pending.pop()
        parent = tiers[name].get("PARENT_REF")
        if parent and parent not in selected:
            check(parent in tiers, "parent-tier", "Unknown parent tier", tier=name, parent=parent)
            selected.add(parent)
            pending.append(parent)
    parents = {t: el.get("PARENT_REF") for t, el in tiers.items() if t in selected}
    for t, p in parents.items():
        check(p is None or p in tiers, "parent-tier", "Unknown parent tier", tier=t, parent=p)
    try:
        order = TopologicalSorter({t: [p] if p else [] for t, p in parents.items()}).static_order()
        order = list(order)
    except CycleError:
        raise Problem("tier-cycle", "Cyclic tier hierarchy") from None

    known = {}
    by_tier = {}
    for tier in order:
        el = tiers[tier]
        only_keys(el.attrib, ["TIER_ID", "LINGUISTIC_TYPE_REF", "PARENT_REF", "ANNOTATOR", "PARTICIPANT",
                             "LANG_REF", "DEFAULT_LOCALE", "EXT_REF"], tier)
        type_name = el.get("LINGUISTIC_TYPE_REF")
        check(type_name in types, "type-ref", "Unknown linguistic type", tier=tier, type=type_name)
        typ = types[type_name]
        only_keys(typ.attrib, ["LINGUISTIC_TYPE_ID", "TIME_ALIGNABLE", "CONSTRAINTS", "GRAPHIC_REFERENCES", "EXT_REF"], type_name)
        kind = typ.get("CONSTRAINTS")
        check(kind in (None, "Symbolic_Association", "Included_In"), "stereotype",
              "Unsupported linguistic stereotype", tier=tier, stereotype=kind)
        symbolic = kind == "Symbolic_Association"
        check(typ.get("TIME_ALIGNABLE", "false" if symbolic else "true") in
              (("false", "0") if symbolic else ("true", "1")), "time-alignable",
              "TIME_ALIGNABLE disagrees with stereotype", tier=tier)
        p = parents[tier]
        check(bool(p) == bool(kind), "parent-tier", "Stereotype requires matching PARENT_REF", tier=tier)
        parent_marks = by_tier.get(p, [])
        starts = [m.span[0] for m in parent_marks]
        if kind == "Included_In" and p:
            check(types[tiers[p].get("LINGUISTIC_TYPE_REF")].get("CONSTRAINTS") != "Symbolic_Association",
                  "parent-tier", "Included_In requires a time-alignable parent tier", tier=tier)

        marks = []
        used_parents = set()
        for wrapper in el:
            check(wrapper.tag == "ANNOTATION" and len(wrapper) == 1,
                  "annotation", "Expected one annotation per wrapper", tier=tier)
            node = wrapper[0]
            local = node.get("ANNOTATION_ID")
            check(local and local not in known, "invalid-id", "Missing or repeated annotation ID", tier=tier, id=local)
            check(len(node) == 1 and node[0].tag == "ANNOTATION_VALUE" and not len(node[0]),
                  "annotation-value", "Expected a plain ANNOTATION_VALUE", tier=tier, id=local)
            value = node[0].text or ""
            parent_id = None
            refs = ()
            optional = {k: v for k, v in node.attrib.items() if k in {"EXT_REF", "LANG_REF"}}
            if symbolic:
                check(node.tag == "REF_ANNOTATION", "annotation-type", "Expected REF_ANNOTATION", id=local)
                only_keys(node.attrib, ["ANNOTATION_ID", "ANNOTATION_REF", *optional], local)
                parent_id = node.get("ANNOTATION_REF")
                parent = known.get(parent_id)
                check(parent and parent.tier == p and parent_id not in used_parents, "association",
                      "Expected one association per parent on the declared tier", id=local, parent=parent_id)
                used_parents.add(parent_id)
                span = parent.span
            else:
                check(node.tag == "ALIGNABLE_ANNOTATION", "annotation-type", "Expected ALIGNABLE_ANNOTATION", id=local)
                only_keys(node.attrib, ["ANNOTATION_ID", "TIME_SLOT_REF1", "TIME_SLOT_REF2", *optional], local)
                refs = (node.get("TIME_SLOT_REF1"), node.get("TIME_SLOT_REF2"))
                times = []
                for ref in refs:
                    item = slots.get(ref)
                    raw = item.get("TIME_VALUE") if item is not None else None
                    check(raw and raw.isascii() and raw.isdecimal(), "time-slot",
                          "Missing or unaligned time slot", tier=tier, id=local, slot=ref)
                    times.append(int(raw))
                span = tuple(times)
                check(span[0] < span[1], "source-span", "Non-positive source interval", id=local, span=span)
                if p:
                    i = bisect_right(starts, span[0]) - 1
                    check(i >= 0 and parent_marks[i].span[1] >= span[1], "containment",
                          "Interval outside its parent annotation", tier=tier, id=local, span=span)
                    parent_id = parent_marks[i].local
            mark = Mark(tier, local, value, span, parent_id, refs, optional)
            known[local] = mark
            marks.append(mark)
        marks.sort(key=lambda m: (m.span, m.local))
        if not symbolic:
            for a, b in zip(marks, marks[1:]):
                check(a.span[1] <= b.span[0], "source-overlap",
                      "Source annotations overlap", tier=tier, first=a.local, second=b.local)
        by_tier[tier] = marks
    return tiers, types, by_tier, header, metadata, doc


def build(manifest, base):
    check(isinstance(manifest, dict), "manifest", "Manifest must be a JSON object")
    only_keys(manifest, ["segments"], "manifest")
    segments = manifest.get("segments")
    check(isinstance(segments, list) and segments, "manifest", "Provide a nonempty segments array")
    merged_tiers, merged_types, taken = {}, {}, set()
    rows, slot_rows, segment_info = [], [], []
    placed = defaultdict(list)
    tier_nodes = {}
    cache = {}
    raw_sources = {}
    definitions = Definitions()
    for seg in segments:
        check(isinstance(seg, dict), "segment", "Segment must be an object")
        only_keys(seg, ["id", "source", "in", "out", "at", "tiers"], "segment")
        name = seg.get("id")
        check(isinstance(name, str) and name and name not in taken, "segment-id", "Expected a unique segment id", id=name)
        taken.add(name)
        source = seg.get("source")
        check(isinstance(source, str) and source, "source", "Expected a source filename", segment=name)
        start, stop, at = (seg.get(k) for k in ("in", "out", "at"))
        check(all(type(n) is int and n >= 0 for n in (start, stop, at)) and start < stop,
              "segment-span", "Use nonnegative integer milliseconds and in < out", segment=name)
        path = (base / source).resolve()
        selectors = seg.get("tiers")
        if "tiers" in seg:
            check(isinstance(selectors, list) and selectors and all(isinstance(n, str) and n for n in selectors),
                  "tier-selector", "tiers must be a nonempty array of tier names", segment=name)
            check(len(set(selectors)) == len(selectors), "tier-selector", "Repeated tier selector", segment=name)
        cache_key = path, frozenset(selectors) if selectors else None
        if cache_key not in cache:
            try:
                if path not in raw_sources:
                    data = path.read_bytes()
                    raw_sources[path] = data, hashlib.sha256(data).hexdigest()
                data, digest = raw_sources[path]
                cache[cache_key] = digest, parse_source(data, selectors)
            except Problem as exc:
                exc.record.update(source=source, segment=name)
                raise
            except (OSError, ET.ParseError) as exc:
                raise Problem("source-read", str(exc), source=source, segment=name) from exc
        digest, (tiers, types, marks, header, metadata, source_doc) = cache[cache_key]
        definitions.add_licenses(source_doc)
        info = {
            **seg, "included_tiers": list(marks), "excluded_tiers": [t for t in tiers if t not in marks],
            "excluded_document_elements": sorted({x.tag for x in source_doc
                                                  if x.tag in {"CONTROLLED_VOCABULARY", "LEXICON_REF", "REF_LINK_SET"}}),
            "sha256": digest, "source_media": [x.attrib for x in header.findall("MEDIA_DESCRIPTOR")],
            "source_header": {
                "attributes": header.attrib,
                "properties": [{"name": x.get("NAME"), "value": x.text or ""} for x in header.findall("PROPERTY")],
                "linked_files": [x.attrib for x in header.findall("LINKED_FILE_DESCRIPTOR")],
            },
        }
        first_row = len(rows)
        local_map = {}
        for tier, items in marks.items():
            attrs = definitions.remap(tiers[tier].attrib, metadata, check)
            type_id = attrs["LINGUISTIC_TYPE_REF"]
            type_attrs = definitions.remap(types[type_id].attrib, metadata, check)
            for target, key, declaration in [(merged_tiers, tier, attrs), (merged_types, type_id, type_attrs)]:
                check(key not in target or declaration == target[key], "definition-conflict",
                      "Incompatible declarations", segment=name, key=key, prior=target.get(key), incoming=declaration)
                target[key] = declaration
            if tier not in tier_nodes:
                tier_nodes[tier] = ET.Element("TIER", attrs)
            for item in items:
                span = project(item.span, (start, stop), at)
                if span is None:
                    continue
                gid = f"a{len(rows) + 1}"
                local_map[item.local] = gid
                parent = local_map.get(item.parent)
                row = {"segment": name, "tier": tier, "source_id": item.local, "output_id": gid,
                       "source_ms": item.span, "output_ms": span, "source_parent": item.parent, "output_parent": parent}
                node = ET.SubElement(tier_nodes[tier], "ANNOTATION")
                if item.slots:
                    slot_ids = []
                    for i, old in enumerate(item.slots):
                        sid = f"ts{len(slot_rows) + 1}"
                        slot_ids.append(sid)
                        clipped = item.span[i] != span[i] - at + start
                        slot_rows.append({"segment": name, "source_annotation": item.local, "source_slot": old,
                                          "source_ms": item.span[i], "output_slot": sid, "output_ms": span[i], "clipped": clipped})
                    anno = ET.SubElement(node, "ALIGNABLE_ANNOTATION", ANNOTATION_ID=gid,
                                         TIME_SLOT_REF1=slot_ids[0], TIME_SLOT_REF2=slot_ids[1])
                    placed[tier].append((span, name, item.local))
                else:
                    check(parent, "closure", "Selected reference lacks its parent", id=item.local, segment=name)
                    anno = ET.SubElement(node, "REF_ANNOTATION", ANNOTATION_ID=gid, ANNOTATION_REF=parent)
                anno.attrib.update(definitions.remap(item.attrs, metadata, check))
                ET.SubElement(anno, "ANNOTATION_VALUE").text = item.value
                rows.append(row)
        info["annotation_count"] = len(rows) - first_row
        info["warnings"] = [] if info["annotation_count"] else ["empty-clip"]
        segment_info.append(info)

    collisions = []
    for tier, occurrences in placed.items():
        active = []
        for (beg, end), name, local in sorted(occurrences):
            active = [t for t in active if t[0] > beg]
            for last, other, old in active:
                collisions.append({"tier": tier, "left": [other, old], "right": [name, local],
                                   "overlap_ms": [beg, min(end, last)]})
            active.append((end, name, local))
    check(not collisions, "target-overlap", "Move a segment or change its source interval", collisions=collisions)

    doc = ET.Element("ANNOTATION_DOCUMENT", AUTHOR="Tier Splice", DATE=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     VERSION="3.0", FORMAT="3.0", attrib={"xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
                     "xsi:noNamespaceSchemaLocation": "http://www.mpi.nl/tools/elan/EAFv3.0.xsd"})
    doc.extend(definitions.licenses.values())
    head = ET.SubElement(doc, "HEADER", TIME_UNITS="milliseconds", MEDIA_FILE="")
    ET.SubElement(head, "PROPERTY", NAME="lastUsedAnnotationId").text = str(len(rows))
    time_order = ET.SubElement(doc, "TIME_ORDER")
    for s in sorted(slot_rows, key=lambda x: x["output_ms"]):
        ET.SubElement(time_order, "TIME_SLOT", TIME_SLOT_ID=s["output_slot"], TIME_VALUE=str(s["output_ms"]))
    doc.extend(tier_nodes.values())
    for attrs in merged_types.values():
        ET.SubElement(doc, "LINGUISTIC_TYPE", attrs)
    definitions.append_languages(doc)
    for kind in sorted({a["CONSTRAINTS"] for a in merged_types.values() if "CONSTRAINTS" in a}):
        ET.SubElement(doc, "CONSTRAINT", STEREOTYPE=kind, DESCRIPTION=kind.replace("_", " "))
    definitions.append_external(doc)
    ET.indent(doc, "  ")
    return doc, {"segments": segment_info, "annotations": rows, "time_slots": slot_rows}


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON edit list")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    if args.output.exists():
        parser.exit(2, f"Output already exists: {args.output}\n")
    try:
        with TemporaryDirectory(dir=args.output.parent) as work:
            out = Path(work) / "result"
            out.mkdir()
            code = 0
            try:
                doc, mapping = build(json.loads(args.manifest.read_text(encoding="utf8")), args.manifest.resolve().parent)
            except (Problem, OSError, ValueError) as exc:
                record = exc.record if isinstance(exc, Problem) else {"code": "input", "message": str(exc)}
                dump(out / "conflicts.json", record)
                code = 2
            else:
                ET.ElementTree(doc).write(out / "merged.eaf", encoding="utf-8", xml_declaration=True)
                dump(out / "mapping.json", mapping)
            out.rename(args.output)
        if code:
            print(f'{record["code"]}: {record["message"]} — {args.output / "conflicts.json"}', file=sys.stderr)
        else:
            for seg in mapping["segments"]:
                if "empty-clip" in seg["warnings"]:
                    print(f'warning: empty-clip {seg["id"]} [{seg["in"]}, {seg["out"]}) produced 0 annotations',
                          file=sys.stderr)
            print(f'{len(mapping["annotations"])} annotations → {args.output / "merged.eaf"}')
        return code
    except OSError as exc:
        parser.exit(2, f"Output error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
