"""Inspect physical TAR layout without reading regular file payloads."""
import argparse
import bisect
import json
import os
import sys

BLOCK = 512
EXT_LIMIT = 8 * 1024 * 1024
TYPES = {"0": "file", "1": "hardlink", "2": "symlink", "3": "char",
         "4": "block", "5": "directory", "6": "fifo", "7": "contiguous"}
EXT = {"x": "local-pax", "g": "global-pax", "L": "gnu-longname", "K": "gnu-longlink"}
NUM_FIELDS = {"mode": (100, 8), "uid": (108, 8), "gid": (116, 8),
              "size": (124, 12), "mtime": (136, 12)}


class MapError(ValueError):
    pass


def invalid(pos, message):
    raise MapError(f"byte {pos} (block {pos // BLOCK}): {message}")


def number(raw, pos):
    # GNU base-256 numbers use the top bit as format marker, next as sign.
    if raw[0] & 128:
        value = int.from_bytes(bytes([raw[0] & 127]) + raw[1:], "big")
        return value - (1 << (8 * len(raw) - 1)) if raw[0] & 64 else value
    digits = raw.strip(b" \0")
    if any(c not in b"01234567" for c in digits):
        invalid(pos, "invalid octal header field")
    return int(digits or b"0", 8)


def string(raw):
    return raw.split(b"\0", 1)[0].decode("utf-8", "surrogateescape")


def source(value, kind, pos):
    return {"value": value, "source": kind, "offset": pos}


def header(raw, pos, overrides):
    checked = raw[:148] + b" " * 8 + raw[156:]
    if number(raw[148:156], pos + 148) not in (
            sum(checked), sum(v if v < 128 else v - 256 for v in checked)):
        invalid(pos, "header checksum mismatch")
    magic = raw[257:265]
    if magic not in (b"ustar\x0000", b"ustar  \0", b"\0" * 8):
        invalid(pos + 257, "unsupported TAR header format")
    flag = chr(raw[156]) if raw[156] else "0"
    if flag not in TYPES and flag not in EXT:
        invalid(pos + 156, f"unsupported member type {flag!r}")
    name = string(raw[:100])
    prefix = string(raw[345:500]) if magic == b"ustar\x0000" else ""
    if prefix:
        name = prefix + "/" + name
    fields = {"path": source(name, "header", pos),
              "linkpath": source(string(raw[157:257]), "header", pos + 157)}
    if prefix:
        fields["path"]["prefix_offset"] = pos + 345
    for key, (start, size) in NUM_FIELDS.items():
        if flag in EXT or key not in overrides:
            fields[key] = source(number(raw[start:start + size], pos + start), "header", pos + start)
    if magic != b"\0" * 8:
        for key, start in (("uname", 265), ("gname", 297)):
            fields[key] = source(string(raw[start:start + 32]), "header", pos + start)
    return flag, fields


def pax_records(raw, start):
    pos = 0
    while pos < len(raw):
        space = raw.find(b" ", pos, pos + 12)
        if space < 0 or not raw[pos:space].isdigit():
            invalid(start + pos, "invalid PAX length")
        end = pos + int(raw[pos:space])
        if not space + 3 < end <= len(raw) or raw[end - 1] != 10:
            invalid(start + pos, "invalid PAX record extent")
        name, sep, value = raw[space + 1:end - 1].partition(b"=")
        if not name or not sep or b"\0" in name:
            invalid(start + pos, "invalid PAX keyword")
        try:
            key = name.decode("utf-8")
        except UnicodeError:
            invalid(start + pos, "invalid PAX keyword encoding")
        # Surrogate escapes round-trip raw BINARY and non-UTF-8 name bytes in JSON.
        yield key, value.decode("utf-8", "surrogateescape"), start + pos, start + end
        pos = end


def inspect(stream):
    length = stream.seek(0, os.SEEK_END)
    stream.seek(0)
    ext_headers, members, segments = [], [], []
    global_attrs, local_attrs = {}, {}
    pending = []

    def span(start, end, role, **owner):
        if end > start:
            segments.append(dict(start=start, end=end, role=role, **owner))

    while True:
        pos = stream.tell()
        raw = stream.read(BLOCK)
        if len(raw) != BLOCK:
            invalid(pos, "expected complete header or double-zero terminator")
        if raw == bytes(BLOCK):
            if pending:
                invalid(pos, "dangling one-shot extension")
            if stream.read(BLOCK) != bytes(BLOCK):
                invalid(pos, "expected two consecutive zero blocks")
            span(pos, pos + 1024, "end-marker")
            if length % BLOCK:
                invalid(length, "trailing partial block")
            start = stream.tell()
            while chunk := stream.read(65536):
                if chunk.strip(b"\0"):
                    invalid(stream.tell() - len(chunk), "nonzero data after end markers")
            span(start, length, "zero-tail")
            break
        kind, base = header(raw, pos, global_attrs.keys() | local_attrs.keys())
        body = pos + BLOCK
        if kind in EXT:
            physical = base["size"]["value"]
            if physical < 0 or physical > EXT_LIMIT:
                invalid(pos + 124, f"extension size outside 0..{EXT_LIMIT}")
            owner = {"extension": len(ext_headers)}
            attrs = global_attrs if kind == "g" else local_attrs
            content = stream.read(physical)
            if len(content) != physical:
                invalid(body, "truncated extension")
            group = EXT[kind]
            changes = []
            if kind in "xg":
                records = pax_records(content, body)
            else:
                key = "path" if kind == "L" else "linkpath"
                if not content.endswith(b"\0") or b"\0" in content[:-1]:
                    invalid(body, "malformed GNU long name/link")
                records = [(key, string(content), body, body + physical)]
            for key, value, offset, record_end in records:
                if key.startswith("GNU.sparse.") or key in ("SCHILY.realsize", "SUN.holesdata") or (
                        key == "SCHILY.filetype" and value == "sparse"):
                    invalid(offset, "sparse layout unsupported")
                if key in ("path", "linkpath", "size") and kind == "g":
                    invalid(offset, f"unsupported global PAX {key}")
                entry = source(value if value != "" else None, group, offset)
                if kind != "g" and key in local_attrs and local_attrs[key]["source"] != group:
                    invalid(offset, "ambiguous mixed GNU and PAX overrides")
                attrs[key] = entry
                changes.append({"key": key, "end": record_end, **entry})
            extension = {"index": len(ext_headers), "kind": group, "header": pos,
                         "declared_name": base["path"]["value"], "records": changes}
            ext_headers.append(extension)
            if kind != "g":
                pending.append(extension)
        else:
            owner = {"member": len(members)}
            attrs = {**base, **global_attrs, **local_attrs}
            declared = attrs["size"]["value"]
            if isinstance(declared, str):
                if not (declared.isascii() and declared.isdigit() and len(declared) <= 30):
                    invalid(attrs["size"]["offset"], "invalid or excessive PAX size")
                declared = int(declared)
            if declared is None or declared < 0:
                invalid(pos, "missing or negative effective size")
            physical = declared if kind in "07" else 0
            member = {"index": len(members), "kind": TYPES[kind], "header": pos,
                      "body": body, "body_size": physical, "raw_path": base["path"]["value"],
                      "attributes": attrs, "extensions": [x["index"] for x in pending]}
            members.append(member)
            for x in pending:
                x["member"] = member["index"]
            pending.clear()
            local_attrs.clear()
        end = body + physical
        nxt = (end + BLOCK - 1) // BLOCK * BLOCK
        if nxt > length:
            invalid(body, "truncated body or alignment padding")
        span(pos, body, "header", **owner)
        span(body, end, "extension-data" if kind in EXT else "payload", **owner)
        span(end, nxt, "padding", **owner)
        stream.seek(nxt)
    return {"format": "tar-pax-map/1", "archive_bytes": length, "members": members,
            "extensions": ext_headers, "segments": segments}


def lookup(report, offset):
    if not 0 <= offset < report["archive_bytes"]:
        raise MapError(f"byte {offset} outside archive")
    ranges = report["segments"]
    row = ranges[bisect.bisect_right(ranges, offset, key=lambda r: r["start"]) - 1]
    result = {"byte": offset, "block": offset // BLOCK, "segment": row}
    member_id = row.get("member")
    if "extension" in row:
        ext = report["extensions"][row["extension"]]
        result["extension"] = ext
        member_id = ext.get("member")
        if row["role"] == "extension-data":
            records = ext["records"]
            index = bisect.bisect_right(records, offset, key=lambda item: item["offset"]) - 1
            record = records[index]
            result["record"] = record
            # Match the source, not just the value: later equal writes replace provenance.
            candidates = report["members"] if member_id is None else [report["members"][member_id]]
            result["effective_for_members"] = [
                m["index"] for m in candidates
                if m["attributes"].get(record["key"], {}).get("offset") == record["offset"]
            ]
    if member_id is not None:
        result["member"] = report["members"][member_id]
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", help="seekable uncompressed TAR file")
    q = p.add_mutually_exclusive_group()
    q.add_argument("--byte", type=int, action="append", help="look up a byte offset (repeatable)")
    q.add_argument("--block", type=int, action="append", help="look up start of 512-byte block (repeatable)")
    p.add_argument("--json", action="store_true", help="write machine-readable provenance or query result")
    a = p.parse_args(argv)
    try:
        with open(a.archive, "rb") as stream:
            report = inspect(stream)
        offsets = a.byte or [i * BLOCK for i in a.block or []]
        if offsets:
            hits = [lookup(report, i) for i in offsets]
            if a.json:
                print(json.dumps(hits, indent=2))
            else:
                for hit in hits:
                    s = hit["segment"]
                    who = hit.get("member", {}).get("attributes", {}).get("path", {}).get("value")
                    record = hit.get("record")
                    detail = ""
                    if record:
                        detail = (f' {ascii(record["key"])}={ascii(record["value"])}'
                                  f' effective for members {hit["effective_for_members"]}')
                    print(f'{hit["byte"]} [{s["start"]},{s["end"]}) {s["role"]} '
                          f'{hit.get("extension", {}).get("kind", "")} {ascii(who)}{detail}')
        elif a.json:
            print(json.dumps(report, indent=2))
        else:
            print("INDEX  HEADER BLOCK  BODY BYTES  KIND         PATH (NAME SOURCE @ BYTE)")
            for m in report["members"]:
                path = m["attributes"]["path"]
                print(f'{m["index"]:5}  {m["header"]//512:12}  {m["body_size"]:10}  '
                      f'{m["kind"]:11}  {ascii(path["value"])} ({path["source"]} @ {path["offset"]})')
        return 0
    except (OSError, MapError) as error:
        print(f"tar-map: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
