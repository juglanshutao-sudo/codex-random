#!/usr/bin/env python3
"""Project selected VOTable BINARY2 columns to JSON Lines."""
import argparse
from collections import Counter
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import sys
import tempfile

from binary2 import Field, FormatError, rows
from votxml import inline, ordinal, read_metadata


def select(elements, selector, kind):
    if selector is None:
        if len(elements) == 1:
            return 0
        raise FormatError(f"found {len(elements)} {kind}s; specify a {kind} selector")
    index = ordinal(selector)
    if index is not None:
        matches = [index - 1]
    else:
        matches = [i for i, e in enumerate(elements) if selector in (e.get("ID"), e.get("name"))]
    if len(matches) != 1 or not 0 <= matches[0] < len(elements):
        raise FormatError(f"{kind} {selector!r}: absent or ambiguous; use a one-based #index")
    return matches[0]


def projection(fields, selectors):
    if not selectors:
        names = [f.get("ID") or f.get("name") or "" for f in fields]
        counts = Counter(names)
        return [(i, name if name and counts[name] == 1 and ordinal(name) is None else f"#{i+1}")
                for i, name in enumerate(names)]
    projected = [(select(fields, s, "column"), s) for s in selectors]
    if len({i for i, _ in projected}) != len(selectors):
        raise FormatError("column selected more than once")
    return projected


def extract(path, table_selector, selectors, describe):
    cache = nullcontext(None) if describe else tempfile.TemporaryFile()
    with cache as binary:
        tables = read_metadata(path, table_selector, binary)
        if describe:
            for index, table in enumerate(tables, 1):
                yield {"table": index, "ID": table.get("ID"), "name": table.get("name"),
                       "format": next((e.tag for e in table.findall("DATA/*")), None),
                       "fields": [dict(f.attrib) for f in table.findall("FIELD")]}
            return
        table = tables[select(tables, table_selector, "table")]
        streams = table.findall("DATA/BINARY2/STREAM")
        if len(table.findall("DATA/*")) != 1 or len(streams) != 1 or not inline(streams[0].attrib):
            raise FormatError("selected table requires one inline base64 BINARY2 STREAM")
        if "ref" in table.attrib:
            raise FormatError("referenced TABLE metadata is unsupported")
        fields = table.findall("FIELD")
        selected = projection(fields, selectors)
        layout = [Field.parse(f) for f in fields]
        nrows = None
        if "nrows" in table.attrib:
            nrows = int(table.get("nrows"))
            if nrows < 0:
                raise FormatError("nrows must be nonnegative")
        end = binary.tell()
        binary.seek(0)
        yield from rows(binary, end, layout, selected, nrows)


@contextmanager
def output_file(path):
    if path is None:
        yield sys.stdout
        return
    dest = Path(path)
    stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                         prefix=f".{dest.name}.", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            yield stream
        os.replace(temporary, dest)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="local VOTable XML file, or - for stdin")
    parser.add_argument("-t", "--table", help="TABLE ID, name, or one-based '#N'")
    parser.add_argument("-c", "--column", action="append", help="FIELD ID, name, or '#N'; repeat to order columns")
    parser.add_argument("--describe", action="store_true", help="list tables, serialization and FIELD metadata")
    parser.add_argument("-o", "--output", help="replace this JSONL file only after successful extraction")
    args = parser.parse_args()
    try:
        if args.output and args.file != "-" and Path(args.output).exists() and os.path.samefile(args.output, args.file):
            raise FormatError("input and output must be different files")
        with output_file(args.output) as output:
            for record in extract(sys.stdin.buffer if args.file == "-" else args.file,
                                  args.table, args.column, args.describe):
                print(json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
                      file=output)
    except BrokenPipeError:
        return 0
    except (ValueError, OSError) as exc:
        print(f"nullspine: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
