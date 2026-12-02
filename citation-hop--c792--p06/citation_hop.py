#!/usr/bin/env python3
"""Reconcile one pre-citeproc Pandoc document with explicit CSL-JSON libraries."""
import argparse
from collections import defaultdict
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import tempfile


class InputError(ValueError):
    """An input cannot be audited faithfully."""


def unique_fields(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise InputError(f"duplicate JSON object member {name!r}")
        obj[name] = value
    return obj


def invalid_number(token):
    raise InputError(f"invalid JSON number {token}")


ALREADY_READ = object()


def read_json(path, identities=None):
    try:
        with open(path, encoding="utf-8-sig") as source:
            if identities is not None:
                stat = os.fstat(source.fileno())
                identity = stat.st_dev, stat.st_ino
                if identity in identities:
                    return ALREADY_READ
                identities.add(identity)
            return json.load(source, object_pairs_hook=unique_fields, parse_float=Decimal,
                             parse_constant=invalid_number)
    except (ValueError, UnicodeError, OSError, RecursionError) as error:
        raise InputError(f"{path}: {error}") from error


def child(pointer, key):
    token = str(key).replace("~", "~0").replace("/", "~1")
    return f"{pointer}/{token}"


def location(file, pointer):
    return {"file": str(file), "pointer": pointer}


def read_libraries(paths, keep_records):
    by_id = defaultdict(list)
    records = []
    identities = set()
    sources = []
    for path in paths:
        items = read_json(path, identities)
        if items is ALREADY_READ:
            continue
        sources.append(str(path))
        if not isinstance(items, list):
            raise InputError(f"{path}: expected a CSL-JSON array of records")
        for i, item in enumerate(items):
            if not isinstance(item, dict) or not isinstance(item.get("type"), str) or not item["type"].strip():
                raise InputError(f"{path}: /{i}: expected a record with a nonempty CSL type")
            key = item.get("id")
            if type(key) in (int, Decimal):
                if not (-2**63 <= key < 2**63) or key != int(key):
                    raise InputError(f"{path}: /{i}/id: numeric IDs must be signed 64-bit integers; use a string")
                key = str(int(key))
            if not isinstance(key, str) or not key.strip():
                raise InputError(f"{path}: /{i}/id: expected a nonempty string or integer")
            by_id[key].append(location(path, f"/{i}/id"))
            if keep_records:
                records.append((key, item))
    return by_id, sources, records


def citations(node, pointer, role, file):
    """Visit structural nodes including citation affixes, footnotes and captions."""
    if isinstance(node, dict):
        if node.get("t") == "Cite":
            content = node.get("c")
            if not (isinstance(content, list) and len(content) == 2 and
                    isinstance(content[0], list) and isinstance(content[1], list)):
                raise InputError(f"{file}: {pointer}: expected Cite [records, display inlines]")
            for i, record in enumerate(content[0]):
                key = record.get("citationId") if isinstance(record, dict) else None
                addr = f"{pointer}/c/0/{i}/citationId"
                if not isinstance(key, str) or not key.strip():
                    raise InputError(f"{file}: {addr}: expected a nonempty citation ID")
                yield {"id": key, "role": role, **location(file, addr)}
        for key, value in node.items():
            yield from citations(value, child(pointer, key), role, file)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from citations(value, child(pointer, i), role, file)


def reconcile(doc_path, libraries, keep_records=False):
    document = read_json(doc_path)
    if not isinstance(document, dict):
        raise InputError(f"{doc_path}: expected a Pandoc JSON document object")
    version = document.get("pandoc-api-version")
    blocks, meta = document.get("blocks"), document.get("meta")
    if not (isinstance(version, list) and len(version) >= 2 and
            all(type(v) is int and v >= 0 for v in version) and version[0] == 1):
        raise InputError(f"{doc_path}: expected pandoc-api-version with API major 1")
    if not isinstance(blocks, list) or not isinstance(meta, dict):
        raise InputError(f"{doc_path}: expected blocks array and meta object")
    if any(not isinstance(b, dict) or not isinstance(b.get("t"), str) for b in blocks):
        raise InputError(f"{doc_path}: /blocks: expected tagged Pandoc block objects")
    if "references" in meta and meta["references"] != {"t": "MetaList", "c": []}:
        raise InputError(f"{doc_path}: /meta/references: export embedded references as CSL-JSON and supply them explicitly")
    occurrences = []
    for key, value in meta.items():
        if not isinstance(value, dict) or not isinstance(value.get("t"), str):
            raise InputError(f"{doc_path}: {child('/meta', key)}: expected tagged metadata")
        role = "nocite" if key == "nocite" else "metadata"
        occurrences.extend(citations(value, child("/meta", key), role, doc_path))
    occurrences.extend(citations(blocks, "/blocks", "body", doc_path))

    definitions, sources, records = read_libraries(libraries, keep_records)
    requested = set()
    wildcard = False
    for item in occurrences:
        if item["id"] == "*" and item["role"] == "nocite":
            wildcard = True
        else:
            requested.add(item["id"])
    report = {
        "schema_version": 1, "document": str(doc_path), "pandoc_api_version": version,
        "libraries": sources, "wildcard": wildcard,
        "occurrences": occurrences, "definitions": dict(sorted(definitions.items())),
        "missing": sorted(requested - definitions.keys()),
        "unused": [] if wildcard else sorted(definitions.keys() - requested),
        "duplicates": sorted(k for k, entries in definitions.items() if len(entries) > 1),
    }
    selected = [record for key, record in records if wildcard or key in requested]
    return report, selected


def audit(doc_path, libraries):
    report, _ = reconcile(doc_path, libraries)
    return report


def exact_json(value):
    """Preserve decimal and large-integer metadata across a CSL-JSON export."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(exact_json(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(json.dumps(k) + ": " + exact_json(v) for k, v in value.items()) + "}"
    return json.dumps(value, allow_nan=False)


def text_report(report):
    occs = defaultdict(list)
    for entry in report["occurrences"]:
        occs[entry["id"]].append(entry)
    counts = (f"{len(report['occurrences'])} citation occurrences | "
              f"{len(report['definitions'])} distinct bibliography IDs | "
              f"{len(report['missing'])} missing | {len(report['duplicates'])} duplicate | "
              f"{len(report['unused'])} unused")
    lines = [counts]
    if report["wildcard"]:
        lines.append("nocite @* includes every supplied record.")
    for code in ("missing", "duplicates", "unused"):
        for key in report[code]:
            lines.append(f"{code.upper()} {json.dumps(key, ensure_ascii=False)}")
            places = occs[key] if code == "missing" else report["definitions"][key]
            for entry in places:
                role = f" ({entry['role']})" if "role" in entry else ""
                lines.append(f"  {entry['file']}#{entry['pointer']}{role}")
    return "\n".join(lines) + "\n"


def save_new(path, content):
    """Publish atomically and exclusively, including when concurrent writers race."""
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(content)
        os.link(temp, path)
    finally:
        os.unlink(temp)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path, help="Pandoc JSON AST, before citeproc")
    parser.add_argument("libraries", type=Path, nargs="+", help="CSL-JSON record arrays")
    parser.add_argument("--format", choices=("text", "json", "csljson"), default="text",
                        help="findings, machine report or a clean manuscript bibliography")
    parser.add_argument("-o", "--output", type=Path, help="create a new report file (default: stdout)")
    parser.add_argument("--strict-unused", action="store_true", help="also fail for unused IDs")
    args = parser.parse_args(argv)
    try:
        exporting = args.format == "csljson"
        report, selected = reconcile(args.document, args.libraries, keep_records=exporting)
        failed = bool(report["missing"] or report["duplicates"] or (args.strict_unused and report["unused"]))
        if exporting and failed:
            print("citation-hop: subset export blocked. Review these findings:", file=sys.stderr)
            print(text_report(report), end="", file=sys.stderr)
            return 1
        if exporting:
            content = "[\n" + ",\n".join("  " + exact_json(record) for record in selected) + "\n]\n"
        elif args.format == "json":
            content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        else:
            content = text_report(report)
        if args.output is None:
            sys.stdout.write(content)
        else:
            save_new(args.output, content)
    except (OSError, ValueError, RecursionError) as error:
        print(f"citation-hop: {error}", file=sys.stderr)
        return 2
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
