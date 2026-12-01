#!/usr/bin/env python3
"""Audit and migrate Web Annotation text selectors across two local revisions."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit
import uuid

from anchor import CONTEXT, evaluate, fits, flanks, occurrences

ANNO = "http://www.w3.org/ns/anno.jsonld"
FORMAT = "margin-anchor/1"


class Finding(ValueError):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


def checked(condition, status, reason):
    if not condition:
        raise Finding(status, reason)


def snapshot(path, identifier):
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    return text, {"source": identifier, "sha256": hashlib.sha256(raw).hexdigest(),
                  "logical_codepoints": len(text), "bytes": len(raw)}


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def new_file(path, data):
    # Linking a completely written sibling atomically publishes a new name.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def absolute_iri(value):
    return (isinstance(value, str) and bool(value) and not any(c.isspace() for c in value)
            and bool(urlsplit(value).scheme))


def records(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and value.get("type") == "AnnotationPage":
        if value.get("@context", ANNO) != ANNO:
            raise ValueError("page uses an unsupported JSON-LD context")
        items = value.get("items")
        if not isinstance(items, list):
            raise ValueError("AnnotationPage requires an items array")
        return items
    if isinstance(value, dict) and value.get("type") == "Annotation":
        return [value]
    raise ValueError("expected an Annotation, annotation array, or AnnotationPage")


def target_parts(annotation, source):
    checked(isinstance(annotation, dict) and annotation.get("type") == "Annotation",
            "invalid", "record must be an Annotation")
    checked(absolute_iri(annotation.get("id")), "invalid", "annotation requires an absolute IRI id")
    checked(annotation.get("@context", ANNO) == ANNO, "unsupported", "annotation uses an unsupported JSON-LD context")
    target = annotation.get("target")
    checked(isinstance(target, dict), "unsupported", "expected one target object")
    checked(isinstance(target.get("source"), str), "unsupported", "expected a source IRI string")
    checked(target["source"] == source, "foreign", "target belongs to a different source")
    checked(set(target) <= {"source", "selector", "type"} and
            target.get("type", "SpecificResource") == "SpecificResource",
            "unsupported", "target carries additional selection or identity semantics")
    selectors = target.get("selector")
    if not isinstance(selectors, list):
        selectors = [selectors]
    types = {}
    for s in selectors:
        checked(isinstance(s, dict), "invalid", "selector must be an object")
        kind = s.get("type")
        checked(isinstance(kind, str) and kind in {"TextQuoteSelector", "TextPositionSelector"},
                "unsupported", "selector type outside the plain-text profile")
        checked(kind not in types, "unsupported", "multiple selectors of the same type")
        allowed = {"type", "exact", "prefix", "suffix"} if kind == "TextQuoteSelector" else {"type", "start", "end"}
        checked(set(s) <= allowed, "unsupported", "extra selector semantics require review")
        types[kind] = s
    checked(types, "invalid", "no selectors present")
    return types.get("TextQuoteSelector"), types.get("TextPositionSelector")


def original(annotation, source, old):
    qsel, psel = target_parts(annotation, source)
    if psel:
        start, end = psel.get("start"), psel.get("end")
        checked(type(start) is int and type(end) is int and 0 <= start < end <= len(old),
                "invalid", "old position must be a nonempty in-range code-point interval")
    if not qsel:
        return start, old[start:end], "", ""
    exact, pre, post = qsel.get("exact"), qsel.get("prefix", ""), qsel.get("suffix", "")
    checked(isinstance(exact, str) and bool(exact) and isinstance(pre, str) and isinstance(post, str),
            "invalid", "quote requires nonempty exact and string contexts")
    checked(all("\r" not in s for s in (exact, pre, post)), "invalid",
            "selectors must use logical LF text")
    if psel:
        checked(old[start:end] == exact and fits(old, start, len(exact), pre, post),
                "invalid", "quote, context or range disagrees with original snapshot")
    else:
        found = (i for i in occurrences(old, exact) if fits(old, i, len(exact), pre, post))
        start = next(found, None)
        checked(start is not None, "invalid", "quotation and context absent from original snapshot")
        checked(next(found, None) is None, "ambiguous-origin",
                "quotation and context identify multiple passages in original snapshot")
    return start, exact, pre, post


def excerpt(text, start, exact):
    end = start+len(exact)
    prefix, suffix = flanks(text, start, end)
    return {"start": start, "end": end, "prefix": prefix, "suffix": suffix}


def migrate(annotation, old, new, old_source, new_source, limit):
    row = {"original_annotation": annotation}
    try:
        at, quote, pre, post = original(annotation, old_source, old)
    except Finding as exc:
        row.update(status=exc.status, reason=str(exc))
        return row, None
    status, start, hits, reason = evaluate(old, new, at, quote, pre, post)
    row.update(status=status, reason=reason, exact=quote, old=excerpt(old, at, quote),
               candidate_count=len(hits), candidates=[excerpt(new, i, quote) for i in hits[:limit]])
    if start is None:
        return row, None
    selected = excerpt(new, start, quote)
    row["selected"] = selected
    updated = copy.deepcopy(annotation)
    target = updated["target"]
    target["source"] = new_source
    target["selector"] = [
        {"type": "TextQuoteSelector", "exact": quote,
         "prefix": selected["prefix"], "suffix": selected["suffix"]},
        {"type": "TextPositionSelector", "start": start, "end": start+len(quote)},
    ]
    # Re-read the exported W3C target independently of how the match was found.
    if original(updated, new_source, new)[:2] != (start, quote):
        raise RuntimeError("generated selectors failed readback")
    return row, updated


def compare(annotations, old, new, old_info, new_info, limit):
    rows, confirmed, counts = [], [], {}
    for n, annotation in enumerate(records(annotations)):
        row, updated = migrate(annotation, old, new, old_info["source"], new_info["source"], limit)
        row["item"] = n
        rows.append(row)
        counts[row["status"]] = counts.get(row["status"], 0)+1
        if updated:
            confirmed.append(updated)
    page = None
    if confirmed:
        digest = hashlib.sha256(json_bytes(confirmed)).hexdigest()
        page = {"@context": ANNO, "id": uuid.uuid5(uuid.NAMESPACE_URL, digest).urn,
                "type": "AnnotationPage", "items": confirmed}
    return {"format": FORMAT, "old": old_info, "new": new_info,
            "offsets": "Unicode code points, half-open; UTF-8 BOM removed, CRLF/CR to LF",
            "summary": counts, "review": rows,
            "page": page}


def load_json(path):
    def reject_constant(value):
        raise ValueError("nonstandard JSON constant: " + value)
    def distinct_pairs(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError("duplicate JSON key: " + key)
            data[key] = value
        return data
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject_constant,
                      object_pairs_hook=distinct_pairs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    migrate_cmd = sub.add_parser("compare", help="write review bundle for two snapshots")
    migrate_cmd.add_argument("old", type=Path)
    migrate_cmd.add_argument("new", type=Path)
    migrate_cmd.add_argument("annotations", type=Path)
    migrate_cmd.add_argument("--old-source", required=True, help="original target source identifier")
    migrate_cmd.add_argument("--new-source", required=True, help="revised target source identifier")
    migrate_cmd.add_argument("--candidate-limit", type=int, default=12, help="max excerpts per item (default 12)")
    export_cmd = sub.add_parser("export", help="extract confirmed W3C AnnotationPage from a bundle")
    export_cmd.add_argument("bundle", type=Path)
    for cmd in (migrate_cmd, export_cmd):
        cmd.add_argument("--out", type=Path, help="new output file, default stdout")
    args = parser.parse_args(argv)
    try:
        if args.command == "compare":
            if args.candidate_limit < 1 or not all(absolute_iri(s) for s in (args.old_source, args.new_source)):
                raise ValueError("absolute source IRIs and a positive candidate limit are required")
            old, old_info = snapshot(args.old, args.old_source)
            new, new_info = snapshot(args.new, args.new_source)
            value = compare(load_json(args.annotations), old, new, old_info, new_info, args.candidate_limit)
            summary = ", ".join(f"{n} {k}" for k, n in sorted(value["summary"].items()))
            print(f"Reviewed {len(value['review'])} · {summary or 'no annotations'}", file=sys.stderr)
        else:
            bundle = load_json(args.bundle)
            if not isinstance(bundle, dict) or bundle.get("format") != FORMAT:
                raise ValueError("unrecognized review bundle")
            value = bundle.get("page")
            if value is None:
                raise ValueError("no confirmed annotations to export; inspect the review ledger")
            if not isinstance(value, dict) or value.get("type") != "AnnotationPage":
                raise ValueError("missing AnnotationPage in bundle")
            records(value)
        data = json_bytes(value)
        if args.out:
            new_file(args.out, data)
        else:
            sys.stdout.buffer.write(data)
        return 0
    except (ValueError, OSError) as exc:
        print(f"margin-anchor: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
