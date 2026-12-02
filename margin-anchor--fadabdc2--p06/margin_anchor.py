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
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        return False
    try:
        return bool(urlsplit(value).scheme)
    except ValueError:
        return False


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
    row["selected"] = excerpt(new, start, quote)
    return row, retarget(annotation, new_source, new, start, quote)


def retarget(annotation, new_source, new, start, quote):
    selected = excerpt(new, start, quote)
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
    return updated


def annotation_page(confirmed):
    if not confirmed:
        return None
    digest = hashlib.sha256(json_bytes(confirmed)).hexdigest()
    return {"@context": ANNO, "id": uuid.uuid5(uuid.NAMESPACE_URL, digest).urn,
            "type": "AnnotationPage", "items": confirmed}


def compare(annotations, old, new, old_info, new_info, limit):
    rows, confirmed, counts = [], [], {}
    for n, annotation in enumerate(records(annotations)):
        row, updated = migrate(annotation, old, new, old_info["source"], new_info["source"], limit)
        row["item"] = n
        rows.append(row)
        counts[row["status"]] = counts.get(row["status"], 0)+1
        if updated:
            confirmed.append(updated)
    return {"format": FORMAT, "old": old_info, "new": new_info,
            "offsets": "Unicode code points, half-open; UTF-8 BOM removed, CRLF/CR to LF",
            "summary": counts, "review": rows,
            "page": annotation_page(confirmed)}


DECISION_FORMAT = "margin-anchor/decision/1"


def fingerprint(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                         allow_nan=False).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def decision_for(bundle, item, start, reviewer, reason, comparison_digest=None):
    """Bind an explicit choice to the exact automatic comparison the editor saw."""
    if not isinstance(bundle, dict) or bundle.get("format") != FORMAT or "adjudication" in bundle:
        raise ValueError("decision requires the original automatic comparison bundle")
    rows = bundle.get("review")
    if type(item) is not int or not isinstance(rows, list) or not 0 <= item < len(rows):
        raise ValueError("item must identify an existing zero-based ledger row")
    row = rows[item]
    if not isinstance(row, dict) or row.get("status") not in ("ambiguous", "review"):
        raise ValueError("only a review or ambiguous item can receive a candidate decision")
    if not all(isinstance(label, str) and label.strip() for label in (reviewer, reason)):
        raise ValueError("reviewer and reason must both contain text")
    candidates = row.get("candidates")
    if not isinstance(candidates, list) or type(start) is not int:
        raise ValueError("choose an explicit code-point start from displayed candidates")
    matches = [c for c in candidates if isinstance(c, dict) and c.get("start") == start]
    if len(matches) != 1:
        raise ValueError("start must match a displayed candidate; widen --candidate-limit if needed")
    annotation = row.get("original_annotation")
    if not isinstance(annotation, dict) or not isinstance(row.get("exact"), str):
        raise ValueError("bundle lacks original annotation evidence")
    receipt = {"format": DECISION_FORMAT, "comparison_sha256": comparison_digest or fingerprint(bundle),
               "item": item, "annotation_id": annotation.get("id"), "original_status": row["status"],
               "old": bundle.get("old"), "new": bundle.get("new"), "exact": row["exact"],
               "selection": matches[0], "reviewer": reviewer.strip(), "reason": reason.strip()}
    receipt["decision_sha256"] = fingerprint(receipt)
    return receipt


def replay_decisions(bundle, new, receipts):
    """Verify every receipt before publishing a derived page in original order."""
    digest = fingerprint(bundle)
    by_item = {}
    for receipt in receipts:
        if not isinstance(receipt, dict) or receipt.get("format") != DECISION_FORMAT:
            raise ValueError("unrecognized editorial decision")
        if receipt.get("comparison_sha256") != digest:
            raise ValueError("decision belongs to a different comparison; inspect the current ledger")
        selection = receipt.get("selection")
        if not isinstance(selection, dict):
            raise ValueError("decision has no selected range")
        item = receipt.get("item")
        expected = decision_for(bundle, item, selection.get("start"), receipt.get("reviewer"),
                                receipt.get("reason"), digest)
        if fingerprint(receipt) != fingerprint(expected):
            raise ValueError("decision contents or digest differ from the inspected evidence")
        if item in by_item:
            raise ValueError(f"multiple decisions for item {item}")
        by_item[item] = expected
    resolved = copy.deepcopy(bundle)
    annotations = []
    counts = {}
    for row in resolved["review"]:
        receipt = by_item.get(row["item"])
        if receipt:
            row["automatic_status"] = row["status"]
            row["automatic_reason"] = row["reason"]
            row["status"] = "editor-confirmed"
            row["reason"] = receipt["reason"]
            row["selected"] = receipt["selection"]
            row["editor_decision"] = receipt
        if row["status"] in ("confirmed", "editor-confirmed"):
            annotations.append(retarget(row["original_annotation"], bundle["new"]["source"],
                                        new, row["selected"]["start"], row["exact"]))
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    resolved["adjudication"] = {"comparison_sha256": digest, "decisions": len(by_item)}
    resolved["summary"] = counts
    resolved["page"] = annotation_page(annotations)
    return resolved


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
    migrate_cmd.add_argument("--decision", action="append", type=Path, default=[], metavar="RECEIPT",
                             help="replay an editor decision, repeat for additional receipts")
    decide_cmd = sub.add_parser("decide", help="record an editor's choice from a comparison")
    decide_cmd.add_argument("bundle", type=Path)
    decide_cmd.add_argument("--item", type=int, required=True, help="zero-based review item")
    decide_cmd.add_argument("--start", type=int, required=True, help="displayed candidate start offset")
    decide_cmd.add_argument("--reviewer", required=True, help="editor signing off the choice")
    decide_cmd.add_argument("--reason", required=True, help="why the candidate identifies this passage")
    export_cmd = sub.add_parser("export", help="extract confirmed W3C AnnotationPage from a bundle")
    export_cmd.add_argument("bundle", type=Path)
    for cmd in (migrate_cmd, decide_cmd, export_cmd):
        cmd.add_argument("--out", type=Path, help="new output file, default stdout")
    args = parser.parse_args(argv)
    try:
        if args.command == "compare":
            if args.candidate_limit < 1 or not all(absolute_iri(s) for s in (args.old_source, args.new_source)):
                raise ValueError("absolute source IRIs and a positive candidate limit are required")
            old, old_info = snapshot(args.old, args.old_source)
            new, new_info = snapshot(args.new, args.new_source)
            value = compare(load_json(args.annotations), old, new, old_info, new_info, args.candidate_limit)
            if args.decision:
                value = replay_decisions(value, new, [load_json(path) for path in args.decision])
            summary = ", ".join(f"{n} {k}" for k, n in sorted(value["summary"].items()))
            print(f"Reviewed {len(value['review'])} · {summary or 'no annotations'}", file=sys.stderr)
        elif args.command == "decide":
            value = decision_for(load_json(args.bundle), args.item, args.start, args.reviewer, args.reason)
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
