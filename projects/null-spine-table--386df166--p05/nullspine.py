#!/usr/bin/env python3
"""Project selected VOTable BINARY2 columns to JSON Lines."""
import argparse
import base64
import binascii
import io
import json
import sys
from xml.etree import ElementTree as ET

from binary2 import Field, FormatError, rows


def select(elements, selector, kind):
    if selector is None:
        if len(elements) == 1:
            return 0
        raise FormatError(f"found {len(elements)} {kind}s; specify a {kind} selector")
    if selector.startswith("#") and selector[1:].isascii() and selector[1:].isdigit():
        matches = [int(selector[1:]) - 1]
    else:
        matches = [i for i, e in enumerate(elements) if selector in (e.get("ID"), e.get("name"))]
    if len(matches) != 1 or not 0 <= matches[0] < len(elements):
        raise FormatError(f"{kind} {selector!r}: absent or ambiguous; use a one-based #index")
    return matches[0]


def projection(fields, selectors):
    keys = selectors or [e.get("ID") or e.get("name") or f"#{i+1}" for i,e in enumerate(fields)]
    projected = [(select(fields, s, "column"), s) for s in keys]
    if len({i for i, _ in projected}) != len(keys):
        raise FormatError("column selected more than once")
    return projected


def extract(path, table_selector, selectors, describe):
    root = ET.parse(path).getroot()
    if root.tag.rsplit("}", 1)[-1] != "VOTABLE":
        raise FormatError("expected VOTABLE document")
    prefix = root.tag[:-7]
    tables = list(root.iter(prefix + "TABLE"))
    if describe:
        for index, table in enumerate(tables, 1):
            fields = table.findall(prefix + "FIELD")
            yield {"table": index, "ID": table.get("ID"), "name": table.get("name"),
                   "fields": [dict(f.attrib) for f in fields]}
        return
    table = tables[select(tables, table_selector, "table")]
    fields = table.findall(prefix + "FIELD")
    projected = projection(fields, selectors)
    layout = [Field.parse(e) for e in fields]
    stream = table.find("/".join(prefix + tag for tag in ("DATA", "BINARY2", "STREAM")))
    if stream is None or stream.get("encoding") != "base64" or "href" in stream.attrib:
        raise FormatError("selected table requires an inline base64 BINARY2 STREAM")
    try:
        raw = base64.b64decode(b"".join((stream.text or "").encode("ascii").split()), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise FormatError(f"invalid base64 STREAM: {exc}") from exc
    nrows = int(table.get("nrows")) if "nrows" in table.attrib else None
    yield from rows(io.BytesIO(raw), len(raw), layout, projected, nrows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="local VOTable XML file, or - for stdin")
    parser.add_argument("-t", "--table", help="TABLE ID, name, or one-based '#N'")
    parser.add_argument("-c", "--column", action="append", help="FIELD ID, name, or '#N'; repeat to order columns")
    parser.add_argument("--describe", action="store_true", help="list tables and FIELD metadata")
    args = parser.parse_args()
    try:
        for record in extract(sys.stdin.buffer if args.file == "-" else args.file,
                              args.table, args.column, args.describe):
            print(json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
    except BrokenPipeError:
        return 0
    except (ValueError, OSError, ET.ParseError) as exc:
        print(f"nullspine: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
