#!/usr/bin/env python3
"""Build and reopen a reversible CSV stack with field mappings (Python 3.9+)."""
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
import zipfile
from pathlib import Path

LINEAGE = ["_source", "_record", "_line_start", "_line_end"]
ENDINGS = ("\r", "\n", "\r\n", "")
ENCODINGS = ("utf-8", "utf-8-sig", "latin-1", "cp1252")


class Problem(ValueError):
    """An invalid table, mapping or bundle."""


def require(condition, message):
    if not condition:
        raise Problem(message)


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, f"duplicate JSON key {key!r}")
        data[key] = value
    return data


def json_load(data):
    return json.loads(data, object_pairs_hook=unique_object)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def names(values, label):
    require(isinstance(values, list) and values, f"expected nonempty {label} list")
    require(all(isinstance(v, str) and v for v in values), f"empty or invalid {label}")
    require(len(set(values)) == len(values), f"duplicate {label}")
    return values


def dialect(source):
    delim = source["delimiter"]
    enc = source["encoding"]
    require(isinstance(delim, str) and len(delim) == 1 and delim not in '\r\n"\x00',
            f"invalid delimiter {delim!r}")
    require(enc in ENCODINGS, f"unsupported encoding {enc!r}")
    return delim, enc


def mapped_columns(header, mapping, fields):
    names(header, "source header")
    require(isinstance(mapping, dict) and set(mapping) == set(header),
            f"map must cover the header exactly: {header!r}")
    targets = [mapping[k] for k in header if mapping[k] is not None]
    require(targets and all(t in fields for t in targets), "invalid or empty mapping targets")
    require(len(set(targets)) == len(targets), "multiple columns map to one field")
    return [fields.index(mapping[k]) if mapping[k] is not None else None for k in header]


def source_ids(sources):
    require(isinstance(sources, list) and sources, "expected a nonempty sources list")
    return names([s["id"] for s in sources], "source ID")


def validate_fields(fields):
    names(fields, "canonical field")
    require(set(fields).isdisjoint(LINEAGE), "canonical field conflicts with lineage")


def spelling(value, quoted):
    return '"' + value.replace('"', '""') + '"' if quoted else value


def layout_of(raw, values, delimiter):
    """Recover lexical choices by matching parsed values against the text once."""
    cursor = 0
    quoted = []
    for i, value in enumerate(values):
        if i:
            require(raw.startswith(delimiter, cursor), "unexpected delimiter")
            cursor += 1
        in_quotes = raw.startswith('"', cursor)
        if in_quotes:
            quoted.append(i)
        else:
            require('"' not in value, "quote inside unquoted field")
        token = spelling(value, in_quotes)
        require(raw.startswith(token, cursor), "unsupported quoting")
        cursor += len(token)
    ending = raw[cursor:]
    require(ending in ENDINGS, "unexpected characters at end of record")
    return [ending, quoted]


def source_records(text, delimiter):
    stream = io.StringIO(text, newline="")
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    record = 0
    while True:
        start = stream.tell()
        line = reader.line_num + 1
        try:
            values = next(reader)
        except StopIteration:
            return
        except csv.Error as error:
            raise Problem(f"record {record + 1}, line {line}: {error}") from error
        record += 1
        try:
            geometry = layout_of(text[start:stream.tell()], values, delimiter)
        except Problem as error:
            raise Problem(f"record {record}, line {line}: {error}") from error
        yield record, line, reader.line_num, values, geometry


def ingest(config_dir, source, fields, writer):
    required = {"id", "path", "map", "delimiter", "encoding"}
    require(set(source) == required, f"source keys must be {sorted(required)!r}")
    delimiter, encoding = dialect(source)
    path = config_dir / source["path"]
    raw = path.read_bytes()
    # utf-8-sig accepts either form. Record the actual presence of the BOM.
    has_bom = encoding == "utf-8-sig" and raw.startswith(codecs.BOM_UTF8)
    records = source_records(raw.decode(encoding), delimiter)
    first = next(records, None)
    require(first is not None, "expected a header in empty input")
    _, _, _, header, header_layout = first
    columns = mapped_columns(header, source["map"], fields)
    layouts = []
    for number, start, end, values, geometry in records:
        require(len(values) == len(header), f"record {number}, line {start}: "
                f"expected {len(header)} columns, found {len(values)}")
        projected = [""] * len(fields)
        retained = []
        for value, index in zip(values, columns):
            if index is None:
                retained.append(value)
            else:
                projected[index] = value
        writer.writerow([source["id"], number, start, end, *projected])
        layouts.append([*geometry, retained])
    return dict(id=source["id"], filename=path.name, delimiter=delimiter, encoding=encoding,
                bom=has_bom, header=header, map=source["map"], header_layout=header_layout,
                layout=layouts, sha256=sha(raw))


def assemble(config):
    spec = json_load(config.read_bytes())
    require(set(spec) == {"fields", "sources"}, "expected fields and sources in config")
    fields, sources = spec["fields"], spec["sources"]
    validate_fields(fields)
    source_ids(sources)
    table = io.StringIO(newline="")
    writer = csv.writer(table)
    writer.writerow(LINEAGE + fields)
    descriptors = []
    for source in sources:
        try:
            descriptors.append(ingest(config.parent, source, fields, writer))
        except (ValueError, OSError) as error:
            raise Problem(f"{source['id']}: {error}") from error
    data = table.getvalue().encode()
    manifest = dict(format="sheet-provenance/1", fields=fields, sources=descriptors,
                    table_sha256=sha(data))
    # Validate the complete inverse before producing a bundle.
    reconstruct(manifest, data)
    return manifest, data


def render(values, geometry, delimiter):
    ending, quoted = geometry
    require(ending in ENDINGS and isinstance(quoted, list), "invalid record layout")
    require(all(type(i) is int and 0 <= i < len(values) for i in quoted), "bad quote index")
    quotes = set(quoted)
    return delimiter.join(spelling(value, i in quotes) for i, value in enumerate(values)) + ending


def physical_lines(record):
    return len(re.findall(r"\r\n|[\r\n]", record)) + int(not record.endswith(("\n", "\r")))


def restore_source(src, fields, rows):
    delimiter, encoding = dialect(src)
    header = src["header"]
    columns = mapped_columns(header, src["map"], fields)
    pieces = [render(header, src["header_layout"], delimiter)]
    line = 1 + physical_lines(pieces[0])
    require(isinstance(src["layout"], list), "invalid layout")
    absent = set(range(len(fields))) - set(columns)
    for number, (ending, quoted, retained) in enumerate(src["layout"], 2):
        row = next(rows, None)
        require(row is not None and len(row) == len(LINEAGE) + len(fields),
                f"missing or malformed merged record {number}")
        cells = row[len(LINEAGE):]
        require(all(cells[i] == "" for i in absent), "value in unmapped canonical field")
        require(isinstance(retained, list) and columns.count(None) == len(retained),
                "retained field count mismatch")
        extra = iter(retained)
        values = [next(extra) if i is None else cells[i] for i in columns]
        piece = render(values, [ending, quoted], delimiter)
        end = line + physical_lines(piece) - 1
        require(row[:4] == [src["id"], str(number), str(line), str(end)],
                f"lineage mismatch in {src['id']!r} record {number}")
        pieces.append(piece)
        line = end + 1
    require(type(src["bom"]) is bool, "invalid BOM flag")
    if encoding == "utf-8-sig" and not src["bom"]:
        encoding = "utf-8"
    raw = "".join(pieces).encode(encoding)
    require(sha(raw) == src["sha256"], f"source digest mismatch: {src['id']!r}")
    return raw


def reconstruct(manifest, data, selected=None):
    require(manifest["format"] == "sheet-provenance/1", "unsupported bundle format")
    require(sha(data) == manifest["table_sha256"], "merged table digest mismatch")
    fields, sources = manifest["fields"], manifest["sources"]
    validate_fields(fields)
    ids = source_ids(sources)
    require(selected is None or selected in ids, f"unknown source {selected!r}")
    rows = csv.reader(io.StringIO(data.decode(), newline=""), strict=True)
    require(next(rows, None) == LINEAGE + fields, "merged table header mismatch")
    output = None
    for src in sources:
        raw = restore_source(src, fields, rows)
        if src["id"] == selected:
            output = raw
    require(next(rows, None) is None, "unexpected merged records")
    return output


def trace_record(manifest, source_id, record_number, original):
    """Explain one observation using bytes already checked against the source digest."""
    src = next(s for s in manifest["sources"] if s["id"] == source_id)
    count = len(src["layout"])
    require(count > 0, f"source {source_id!r} contains only a header")
    require(2 <= record_number <= count + 1,
            f"data record must be between 2 and {count + 1} for {source_id!r}")
    records = source_records(original.decode(src["encoding"]), src["delimiter"])
    for number, start, end, values, _ in records:
        if number == record_number:
            columns = [{"header": h, "field": src["map"][h], "value": v}
                       for h, v in zip(src["header"], values)]
            mapped = set(src["map"].values())
            return {"source": source_id, "filename": src["filename"], "record": number,
                    "physical_lines": [start, end], "source_sha256": src["sha256"],
                    "columns": columns,
                    "absent_fields": [f for f in manifest["fields"] if f not in mapped]}
    raise Problem(f"record {record_number} missing from reconstructed source")


def pack(manifest, data):
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        for name, payload in [("table.csv", data), ("manifest.json", json.dumps(
                manifest, ensure_ascii=False, separators=(",", ":")).encode())]:
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, payload)
    return result.getvalue()


def unpack(path):
    with zipfile.ZipFile(path) as archive:
        require(sorted(archive.namelist()) == ["manifest.json", "table.csv"], "unexpected bundle members")
        return json_load(archive.read("manifest.json")), archive.read("table.csv")


def publish(path, data):
    """Publish a finished file without overwriting another concurrent writer."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        name = f.name
    try:
        Path(name).write_bytes(data)
        os.link(name, path)
    finally:
        os.unlink(name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    build = commands.add_parser("assemble", help="map sources and create a new ZIP bundle")
    build.add_argument("config", type=Path)
    build.add_argument("out", type=Path)
    for action, help_text in [("verify", "reconstruct all inputs and verify SHA-256"),
                              ("export", "write the UTF-8 merged CSV"),
                              ("restore", "write one byte-identical source file")]:
        sub = commands.add_parser(action, help=help_text)
        sub.add_argument("bundle", type=Path)
        if action == "restore":
            sub.add_argument("source")
        if action != "verify":
            sub.add_argument("out", type=Path)
    trace = commands.add_parser("trace", help="explain one source record and its field mappings as JSON")
    trace.add_argument("bundle", type=Path)
    trace.add_argument("source", help="value of _source in the merged table")
    trace.add_argument("record", type=int, help="value of _record (header is 1, data begins at 2)")
    a = cli.parse_args()
    # Source and archive readers share the same contract in each CLI process.
    # This bound also fits the C long accepted by older Python on Windows.
    csv.field_size_limit(2**31 - 1)
    try:
        if a.command == "assemble":
            manifest, data = assemble(a.config)
            publish(a.out, pack(manifest, data))
        else:
            manifest, data = unpack(a.bundle)
            original = reconstruct(manifest, data, getattr(a, "source", None))
            if a.command == "trace":
                report = trace_record(manifest, a.source, a.record, original)
                print(json.dumps(report, ensure_ascii=False, indent=2))
                return 0
            if a.command == "export":
                publish(a.out, data)
            elif a.command == "restore":
                publish(a.out, original)
        for src in manifest["sources"]:
            print(f"{src['id']}\t{len(src['layout'])} data records\t{src['sha256']}")
    except (ValueError, OSError, TypeError, KeyError, IndexError, csv.Error, zipfile.BadZipFile,
            RuntimeError) as error:
        print(f"sheet-provenance: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
