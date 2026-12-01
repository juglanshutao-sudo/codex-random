#!/usr/bin/env python3
"""Inspect, trace, and review Darwin Core Archive relationships offline."""
import argparse
import codecs
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path, PurePosixPath

NS = "{http://rs.tdwg.org/dwc/text/}"
RECORD_SCHEMA = "dwc-link/1"
META_LIMIT = 4 * 1024 * 1024


class InputError(ValueError):
    pass


def render(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class Archive:
    def __init__(self, path, stack):
        self.path = path.resolve()
        self.zip = None
        if self.path.is_dir():
            metas = [p.relative_to(self.path).as_posix() for p in self.path.rglob("meta.xml") if p.is_file()]
        else:
            self.zip = stack.enter_context(zipfile.ZipFile(self.path))
            names = self.zip.namelist()
            if len(set(names)) != len(names):
                raise InputError("ZIP has duplicate member names")
            metas = [n for n in names if PurePosixPath(n).name == "meta.xml"]
        if len(metas) != 1:
            raise InputError(f"expected one meta.xml, found {len(metas)}")
        self.meta = self.safe(metas[0])
        self.base = PurePosixPath(self.meta).parent

    @staticmethod
    def safe(name):
        path = PurePosixPath(name)
        if (not name or path.is_absolute() or ".." in path.parts or "\\" in name
                or ":" in name or "\x00" in name or str(path) == "."):
            raise InputError(f"expected a relative in-archive file path, got {name!r}")
        return str(path)

    def open(self, name):
        if self.zip:
            try:
                return self.zip.open(name)
            except KeyError as exc:
                raise InputError(f"missing archive member: {name}") from exc
        local = (self.path / name).resolve()
        if not local.is_relative_to(self.path):
            raise InputError(f"path outside archive: {name}")
        return local.open("rb")


def natural(value, label):
    if not re.fullmatch(r"[0-9]+", value or ""):
        raise InputError(f"{label}: expected a nonnegative integer, got {value!r}")
    return int(value)


def uri(value, label):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*:[^\s]+", value):
        raise InputError(f"{label}: expected a term URI, got {value!r}")
    return value


def symbol(value):
    return {r"\t": "\t", r"\r": "\r", r"\n": "\n", r"\r\n": "\r\n"}.get(value, value)


def descriptor(archive):
    with archive.open(archive.meta) as file:
        raw = file.read(META_LIMIT + 1)
    if len(raw) > META_LIMIT:
        raise InputError("meta.xml exceeds 4 MiB")
    root = ET.fromstring(raw)
    if root.tag != NS + "archive" or len(root.findall(NS + "core")) != 1:
        raise InputError("expected a Darwin Core archive with exactly one core")
    extensions = root.findall(NS + "extension")
    tables = []
    for number, el in enumerate(root.findall(NS + "core") + extensions):
        role = "extension" if number else "core"
        row_type = uri(el.get("rowType", ""), f"{role} rowType")
        ids = el.findall(NS + ("coreid" if number else "id"))
        if len(ids) != 1 and (extensions or ids):
            raise InputError(f"{role}: expected one {'coreid' if number else 'id'}")
        key = natural(ids[0].get("index"), "ID index") if ids else None
        locations = [str(archive.base / archive.safe((loc.text or "").strip()))
                     for loc in el.findall(f"{NS}files/{NS}location")]
        if not locations or len(set(locations)) != len(locations):
            raise InputError(f"{role}: locations must be present and distinct")
        fields = []
        terms = set()
        for f in el.findall(NS + "field"):
            term = uri(f.get("term", ""), "field")
            index = natural(f.get("index"), "field index") if "index" in f.attrib else None
            if term in terms or (index is None and "default" not in f.attrib):
                raise InputError(f"{term}: duplicate term or missing index/default")
            terms.add(term)
            fields.append({"term": term, "index": index, "default": f.get("default")})
        if not fields:
            raise InputError(f"{role}: expected at least one field")
        delim = symbol(el.get("fieldsTerminatedBy", ","))
        quote = symbol(el.get("fieldsEnclosedBy", '"'))
        end = symbol(el.get("linesTerminatedBy", r"\n"))
        if (len(delim) != 1 or len(quote) > 1 or delim == quote or delim in "\r\n"
                or (quote and quote in "\r\n") or end not in ("\n", "\r", "\r\n")):
            raise InputError(f"{role}: unsupported delimiter, quoting or line ending")
        enc = codecs.lookup(el.get("encoding", "UTF-8")).name
        tables.append({"role": role, "rowType": row_type, "key_index": key, "files": locations,
                       "fields": fields, "delimiter": delim, "quote": quote, "encoding": enc,
                       "header_lines": natural(el.get("ignoreHeaderLines", "0"), "ignoreHeaderLines")})
    return raw, tables


def read_rows(archive, table, number, fingerprints):
    for part, path in enumerate(table["files"]):
        try:
            with archive.open(path) as handle:
                raw = handle.read()
            fingerprints[path] = digest(raw)
            enc = table["encoding"]
            source = io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig" if enc == "utf-8" else enc, newline="")
            headers = table["header_lines"]
            for _ in range(headers):
                if not source.readline():
                    raise InputError("file ended inside declared header lines")
            reader = csv.reader(source, delimiter=table["delimiter"], quotechar=table["quote"] or None,
                                quoting=csv.QUOTE_MINIMAL if table["quote"] else csv.QUOTE_NONE, strict=True)
            indices = [f["index"] for f in table["fields"] if f["index"] is not None]
            key_index = table["key_index"]
            required = max(indices + ([key_index] if key_index is not None else []), default=-1) + 1
            last = headers
            for ordinal, cells in enumerate(reader, 1):
                start, last = last + 1, headers + reader.line_num
                values = {}
                for f in table["fields"]:
                    i = f["index"]
                    val = cells[i] if i is not None and i < len(cells) else ""
                    values[f["term"]] = f["default"] if not val and f["default"] is not None else val
                key = None if key_index is None else (cells[key_index] if key_index < len(cells) else "")
                yield {"ref": f"t{number}.f{part}.r{ordinal}", "table": number, "file": path,
                       "lines": [start, last], "key": key, "values": values,
                       "issues": ["short_row"] if len(cells) < required else []}
        except (csv.Error, UnicodeError, InputError) as exc:
            raise InputError(f"{path}: {exc}") from exc


def audit(path):
    with ExitStack() as stack:
        archive = Archive(path, stack)
        meta, tables = descriptor(archive)
        fingerprints = {archive.meta: digest(meta)}
        rows = [row for i, table in enumerate(tables) for row in read_rows(archive, table, i, fingerprints)]
    groups = defaultdict(list)
    for row in rows:
        if row["table"] == 0 and row["key"]:
            groups[row["key"]].append(row["ref"])
    counts = Counter()
    for row in rows:
        key = row["key"]
        parents = groups.get(key, ())
        if row["table"] == 0:
            if key is None:
                row["link"] = "unkeyed_core"
            elif not key:
                row["link"] = "missing_id"
            else:
                row["link"] = "duplicate_id" if len(parents) > 1 else "core"
        elif not key:
            row["link"] = "missing_coreid"
        elif len(parents) == 1:
            row["link"] = "linked"
        else:
            row["link"] = "ambiguous" if parents else "orphan"
        if row["link"] in ("duplicate_id", "missing_id", "missing_coreid", "orphan", "ambiguous"):
            row["issues"].append(row["link"])
        counts[row["link"]] += 1
    return {"schema": RECORD_SCHEMA, "fingerprint": digest(render(fingerprints).encode()),
            "sources": fingerprints, "descriptor": archive.meta, "tables": tables, "core_index": dict(groups),
            "rows": rows, "links": dict(counts), "rows_with_issues": sum(bool(r["issues"]) for r in rows)}


def report(path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("schema") != RECORD_SCHEMA:
        raise InputError("expected a dwc-link audit JSON")
    return obj


def comparison_key(key):
    # NFC recognizes canonically equivalent spellings without erasing punctuation or zeros.
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", key.strip()).casefold())


def suggestion_index(rep):
    by_spelling = defaultdict(list)
    for key, refs in rep["core_index"].items():
        normalized = comparison_key(key)
        if normalized:
            by_spelling[normalized].append({"key": key, "core_rows": refs})
    return by_spelling


def suggestions(key, by_spelling):
    if not key:
        return []
    return [entry for entry in by_spelling.get(comparison_key(key), ()) if entry["key"] != key]


def worklist(rep):
    return {"schema": "dwc-link/review-1", "fingerprint": rep["fingerprint"],
            "entries": [{"ref": row["ref"], "file": row["file"], "lines": row["lines"],
                         "key": row["key"], "issues": row["issues"], "decision": "open", "note": ""}
                        for row in rep["rows"] if row["issues"]]}


def handoff(rep, review):
    expected = worklist(rep)
    if (not isinstance(review, dict) or review.get("schema") != expected["schema"]
            or review.get("fingerprint") != rep["fingerprint"] or not isinstance(review.get("entries"), list)):
        raise InputError("review does not belong to this audit")
    entries = {}
    for row in review["entries"]:
        if not isinstance(row, dict) or not isinstance(row.get("ref"), str) or row["ref"] in entries:
            raise InputError("invalid or duplicate review row")
        entries[row["ref"]] = row
    if set(entries) != {r["ref"] for r in expected["entries"]}:
        raise InputError("review row set differs from this audit")
    by_spelling = suggestion_index(rep)
    for row in expected["entries"]:
        edit = entries[row["ref"]]
        if (any(edit.get(k) != row[k] for k in ("file", "lines", "key", "issues"))
                or edit.get("decision") not in ("open", "investigate", "accept")
                or not isinstance(edit.get("note"), str)
                or (edit["decision"] != "open" and not edit["note"].strip())):
            raise InputError(f"invalid review decision or source evidence at {row['ref']}")
        row.update(decision=edit["decision"], note=edit["note"], candidates=rep["core_index"].get(row["key"], []))
        if "orphan" in row["issues"]:
            row["spelling_hints"] = suggestions(row["key"], by_spelling)
    expected["decisions"] = dict(Counter(r["decision"] for r in expected["entries"]))
    return expected


def save(path, text, create_only=False):
    if path is None:
        sys.stdout.write(text)
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as temp:
        name = temp.name
        try:
            temp.write(text)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            os.unlink(name)
            raise
    try:
        if create_only:
            # Publish the completed output atomically only if this name is still unused.
            os.link(name, path)
        else:
            os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for cmd, help_text in (("audit", "inspect ZIP/directory and write a relational catalog"),
                           ("trace", "show every row bearing an exact key"),
                           ("review", "make an editable issue worklist"),
                           ("handoff", "verify decisions and export the issue handoff")):
        sub = subs.add_parser(cmd, help=help_text)
        sub.add_argument("input", type=Path, metavar="ARCHIVE" if cmd == "audit" else "REPORT")
        sub.add_argument("-o", "--output", type=Path)
        if cmd == "trace":
            sub.add_argument("key")
        if cmd == "handoff":
            sub.add_argument("decisions", type=Path)
        if cmd == "audit":
            sub.add_argument("--check", action="store_true", help="exit 1 if any row has issues")
    args = parser.parse_args()
    try:
        if args.output and args.output.resolve() in {p.resolve() for p in (args.input, getattr(args, "decisions", None)) if p}:
            raise InputError("output would overwrite an input")
        create_only = False
        if args.command == "audit":
            if args.output and args.input.is_dir():
                # os.replace operates on the directory entry itself, including symlinks.
                destination = args.output.parent.resolve() / args.output.name
                create_only = destination.is_relative_to(args.input.resolve())
                if create_only and (destination.exists() or destination.is_symlink()):
                    raise InputError("output would replace an existing archive member")
            rep = audit(args.input)
            result = rep
        else:
            rep = report(args.input)
            if args.command == "review":
                result = worklist(rep)
            elif args.command == "handoff":
                result = handoff(rep, json.loads(args.decisions.read_text(encoding="utf-8")))
            else:
                result = {"key": args.key, "spelling_hints": suggestions(args.key, suggestion_index(rep)), "candidates": rep["core_index"].get(args.key, []),
                          "rows": [r for r in rep["rows"] if r["key"] == args.key]}
        save(args.output, render(result), create_only)
        return int(args.command == "audit" and args.check and rep["rows_with_issues"] > 0)
    except (OSError, ValueError, KeyError, TypeError, LookupError, ET.ParseError, zipfile.BadZipFile, RuntimeError) as exc:
        print(f"dwc-link: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
