"""Read-only audit of physical FITS HDUs using the standard library."""
import argparse
import contextlib
import json
import math
import os
import re
import struct
import sys

BLOCK = 2880
MASK = 0xffffffff


def fold(total):
    while total > MASK:
        total = (total & MASK) + (total >> 32)
    return total


def add_words(total, aligned):
    return fold(total + sum(word for (word,) in struct.iter_unpack(">I", aligned)))


CHUNK = BLOCK * 32
END_CARD = b"END".ljust(80)
FIELDS = {"SIMPLE", "XTENSION", "BITPIX", "NAXIS", "PCOUNT", "GCOUNT", "GROUPS",
          "EXTNAME", "DATASUM", "CHECKSUM"}
CHECKS = ("DATASUM", "CHECKSUM")


class LayoutError(ValueError):
    def __init__(self, offset, message):
        super().__init__(message)
        self.offset = offset


def read_up_to(stream, size):
    data = stream.read(size)
    if len(data) == size or not data:
        return data
    parts = bytearray(data)
    while len(parts) < size:
        part = stream.read(size - len(parts))
        if not part:
            break
        parts.extend(part)
    return bytes(parts)


def read_value(card):
    if card[8:10] != b"= ":
        return None
    # A slash is a comment delimiter only after the closing quote.
    text = card[10:].decode("ascii", "replace").lstrip(" ")
    if text.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)' *(?:/.*)?", text)
        return ("string", match[1].replace("''", "'")) if match else None
    return ("scalar", text.split("/", 1)[0].strip())


def issue(row, code, offset, detail):
    row["issues"].append({"code": code, "offset": offset, "detail": detail})


def layout(fields, index, end):
    def require(name, kind):
        if name not in fields:
            raise LayoutError(end, f"missing {name}")
        value, offset = fields[name]
        if value is None or value[0] != kind:
            raise LayoutError(offset, f"invalid {name}")
        return value[1]

    def integer(name, lower=0, upper=None):
        value = require(name, "scalar")
        if not re.fullmatch(r"[+-]?[0-9]+", value):
            raise LayoutError(fields[name][1], f"invalid {name} integer")
        number = int(value)
        if number < lower or upper is not None and number > upper:
            raise LayoutError(fields[name][1], f"{name} out of range")
        return number

    def expect(name, condition):
        if not condition:
            raise LayoutError(fields[name][1], f"invalid {name} for this HDU")

    if index == 0:
        expect("SIMPLE", require("SIMPLE", "scalar") == "T")
        kind = "PRIMARY"
    else:
        kind = require("XTENSION", "string").rstrip()
        expect("XTENSION", bool(kind))
    bitpix = integer("BITPIX", -64, 64)
    expect("BITPIX", bitpix in (8, 16, 32, 64, -32, -64))
    dimensions = integer("NAXIS", upper=999)
    axes = [integer(f"NAXIS{i + 1}") for i in range(dimensions)]
    groups = False
    if "GROUPS" in fields:
        flag = require("GROUPS", "scalar")
        expect("GROUPS", flag in ("T", "F"))
        groups = flag == "T"
    if groups:
        expect("GROUPS", index == 0 and dimensions >= 2 and axes[0] == 0)
    if index == 0 and not groups:
        elements = math.prod(axes) if axes else 0
    else:
        pcount = integer("PCOUNT")
        gcount = integer("GCOUNT", lower=1)
        if kind in ("TABLE", "BINTABLE", "IMAGE"):
            expect("GCOUNT", gcount == 1)
        if kind in ("TABLE", "IMAGE"):
            expect("PCOUNT", pcount == 0)
        if kind in ("TABLE", "BINTABLE"):
            expect("BITPIX", bitpix == 8)
            expect("NAXIS", dimensions == 2)
        shape = axes[1:] if groups else axes
        elements = gcount * (pcount + math.prod(shape)) if dimensions else 0
    size = elements * (abs(bitpix) // 8)
    if size > (1 << 63) - 1:
        raise LayoutError(fields["NAXIS"][1], "declared data exceeds 64-bit file offsets")
    return kind, size


def verify(name, fields, unavailable, complete_header, computed):
    entry = fields.get(name)
    state = {"status": None, "declared": None, "card_offset": None, "computed": computed}
    if entry is None:
        state["status"] = "absent" if complete_header else unavailable
        return state
    field, state["card_offset"] = entry
    if field is None or field[0] != "string":
        state["status"] = "invalid"
        return state
    value = field[1]
    state["declared"] = value
    if not value.strip(" ") and value:
        state["status"] = "undefined"
        return state
    if name == "DATASUM":
        digits = value.strip(" ")
        if not re.fullmatch(r"[0-9]+", digits) or int(digits) > MASK:
            state["status"] = "invalid"
            return state
        target = int(digits)
    else:
        if not value or not all(32 <= ord(char) <= 126 for char in value):
            state["status"] = "invalid"
            return state
        target = MASK
    if computed is None:
        state["status"] = unavailable
    else:
        state["status"] = "ok" if computed == target else "mismatch"
    return state


def audit(stream):
    rows = []
    offset = 0
    while True:
        block = read_up_to(stream, BLOCK)
        if not block and rows:
            break
        start = offset
        index = len(rows)
        row = {"index": index, "type": None, "extname": None, "header_start": start,
               "data_start": None, "data_bytes": None, "end_expected": None,
               "end_observed": None, "layout": "complete", "issues": []}
        rows.append(row)
        fields = {}
        header_sum = 0
        data_sum = None
        complete_header = False
        end_marker = None
        try:
            while True:
                pos = offset
                offset += len(block)
                # Detect EOF before interpreting the next block as more header.
                for cursor in range(0, len(block) - 79, 80):
                    card = block[cursor:cursor + 80]
                    absolute = pos + cursor
                    key = card[:8].decode("ascii", "replace").rstrip()
                    if absolute == start:
                        expected = "XTENSION" if index else "SIMPLE"
                        if key != expected:
                            raise LayoutError(absolute, f"expected first card {expected}")
                    if card == END_CARD:
                        end_marker = absolute
                        tail = block[cursor + 80:]
                        if tail.strip(b" "):
                            bad = next(i for i, b in enumerate(tail) if b != 32)
                            issue(row, "header_padding", absolute + 80 + bad, "expected ASCII space")
                        break
                    if key == "END":
                        raise LayoutError(absolute, "malformed END card")
                    if key in FIELDS or re.fullmatch(r"NAXIS[1-9][0-9]{0,2}", key):
                        if key in fields:
                            if key in CHECKS:
                                fields[key] = (None, absolute)
                                issue(row, "duplicate_card", absolute, key)
                                continue
                            raise LayoutError(absolute, f"duplicate {key}")
                        fields[key] = (read_value(card), absolute)
                if len(block) != BLOCK:
                    row["layout"] = "truncated"
                    issue(row, "truncated_header", offset, "EOF before complete header block")
                    break
                header_sum = add_words(header_sum, block)
                if end_marker is not None:
                    complete_header = True
                    break
                block = read_up_to(stream, BLOCK)
            if complete_header:
                kind, data_bytes = layout(fields, index, end_marker)
                name = fields.get("EXTNAME", (None, None))[0]
                row.update(type=kind, extname=name[1].rstrip() if name else None,
                           data_start=offset, data_bytes=data_bytes,
                           end_expected=offset + data_bytes + (-data_bytes % BLOCK))
                data_end = offset + data_bytes
                data_sum = 0
                while offset < row["end_expected"]:
                    size = min(CHUNK, row["end_expected"] - offset)
                    chunk = read_up_to(stream, size)
                    if offset + len(chunk) > data_end and kind in ("TABLE", "BINTABLE", "IMAGE", "PRIMARY"):
                        pad = b" " if kind == "TABLE" else b"\0"
                        begin = max(0, data_end - offset)
                        if chunk[begin:].strip(pad):
                            bad = next(i for i in range(begin, len(chunk)) if chunk[i] != pad[0])
                            issue(row, "data_padding", offset + bad, f"expected 0x{pad.hex()}")
                    offset += len(chunk)
                    if len(chunk) < size:
                        row["layout"] = "truncated"
                        code = "truncated_data" if offset < data_end else "truncated_padding"
                        issue(row, code, offset, f"expected end {row['end_expected']}")
                        data_sum = None
                        break
                    data_sum = add_words(data_sum, chunk)
        except LayoutError as exc:
            row["layout"] = "invalid"
            issue(row, "invalid_header", exc.offset, str(exc))
        hdu_sum = fold(header_sum + data_sum) if data_sum is not None else None
        for key, computed in zip(CHECKS, (data_sum, hdu_sum)):
            row[key.lower()] = verify(key, fields, row["layout"], complete_header, computed)
        row["end_observed"] = offset
        if row["layout"] != "complete":
            break
    states = {r[k]["status"] for r in rows for k in ("checksum", "datasum")}
    if any(r["issues"] for r in rows) or states.intersection({"invalid", "mismatch"}):
        status = "failed"
    elif states.intersection({"absent", "undefined"}):
        status = "unverified"
    else:
        status = "verified"
    return {"schema": "hdu-ledger/1", "status": status, "bytes_read": offset, "hdus": rows}


def table(report):
    lines = ["HDU  TYPE      NAME        HEADER       DATA   PAYLOAD  END(expected/seen)  DATASUM    CHECKSUM"]
    for row in report["hdus"]:
        show = lambda key: str(row[key]) if row[key] is not None else "?"
        lines.append(f"{row['index']:>3}  {show('type'):<8}  {show('extname'):<10} "
                     f"{show('header_start'):>7}  {show('data_start'):>9}  {show('data_bytes'):>8}  "
                     f"{show('end_expected') + '/' + show('end_observed'):<18}  "
                     f"{row['datasum']['status']:<9}  {row['checksum']['status']}")
        for problem in row["issues"]:
            lines.append(f"     {problem['code']} @ byte {problem['offset']}  {problem['detail']}")
    lines.append(f"{report['status']} | {len(report['hdus'])} HDU | {report['bytes_read']} bytes read")
    return "\n".join(lines)


EXIT = {"verified": 0, "failed": 1, "io_error": 2, "unverified": 3}


def audit_file(path):
    source = contextlib.nullcontext(sys.stdin.buffer) if path == "-" else open(path, "rb")
    with source as stream:
        return audit(stream)


def audit_batch(paths):
    counts = dict.fromkeys(EXIT, 0)
    files = []
    for path in paths:
        try:
            result = audit_file(path)
        except OSError as exc:
            result = {"status": "io_error", "error": str(exc)}
        counts[result["status"]] += 1
        files.append({"path": path, **result})
    status = next(state for state in ("io_error", "failed", "unverified", "verified") if counts[state])
    return {"schema": "hdu-ledger/batch-1", "status": status, "counts": counts, "files": files}


def main():
    parser = argparse.ArgumentParser(description="Audit physical FITS headers, data blocks and checksums.")
    parser.add_argument("files", nargs="+", help="uncompressed FITS paths, or - for stdin")
    parser.add_argument("--json", action="store_true", help="write structured report to stdout")
    args = parser.parse_args()
    if args.files.count("-") > 1:
        parser.error("stdin can only be consumed once")
    try:
        if len(args.files) == 1:
            report = audit_file(args.files[0])
            output = json.dumps(report, indent=2, ensure_ascii=False) if args.json else table(report)
        else:
            report = audit_batch(args.files)
            if args.json:
                output = json.dumps(report, indent=2, ensure_ascii=False)
            else:
                sections = [item["path"] + "\n" + (item.get("error") or table(item))
                            for item in report["files"]]
                sections.append("Files: " + ", ".join(f"{state}={n}" for state, n in report["counts"].items()))
                output = "\n\n".join(sections)
    except OSError as exc:
        print(f"hdu-ledger: {exc}", file=sys.stderr)
        return 2
    try:
        print(output, flush=True)
    except OSError as exc:
        # Stop Python's final buffer flush from changing the documented exit code.
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        print(f"hdu-ledger: {exc}", file=sys.stderr)
        return 2
    return EXIT[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
