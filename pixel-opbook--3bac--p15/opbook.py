#!/usr/bin/env python3
"""Read, write and inspect QOI images using RGB/RGBA Netpbm PAM rasters."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from qoi_codec import END, HEADER, MAX_PIXELS, FormatError, Header, decode, encode, events, read_header

OPS = ("RUN", "INDEX", "DIFF", "LUMA", "RGB", "RGBA")
FILE_LIMIT = MAX_PIXELS * 5 + 4096


def read_file(path):
    with path.open("rb") as handle:
        if os.fstat(handle.fileno()).st_size > FILE_LIMIT:
            raise FormatError("input exceeds file size limit")
        data = handle.read(FILE_LIMIT+1)
    if len(data) > FILE_LIMIT:
        raise FormatError("input exceeds file size limit")
    return data


def read_pam(data, colorspace):
    fp = io.BytesIO(data)
    if fp.readline(4).rstrip(b"\r\n") != b"P7":
        raise FormatError("input must be binary Netpbm PAM (P7)")
    fields = {}
    while True:
        start = fp.tell()
        line = fp.readline(4097)
        if not line or fp.tell() > 4096 or not line.endswith(b"\n"):
            raise FormatError("unterminated or oversized PAM header")
        line = line.strip()
        if line == b"ENDHDR":
            break
        if not line or line.startswith(b"#"):
            continue
        parts = line.split()
        if len(parts) != 2 or parts[0] in fields:
            raise FormatError(f"byte {start}: malformed or duplicate PAM field")
        fields[parts[0]] = parts[1]
    for field in (b"WIDTH", b"HEIGHT", b"DEPTH", b"MAXVAL"):
        if not fields.get(field, b"").isdigit():
            raise FormatError(f"invalid PAM {field.decode()}")
    if fields[b"MAXVAL"] != b"255":
        raise FormatError("only MAXVAL 255 is supported")
    header = Header(*(int(fields[x]) for x in (b"WIDTH", b"HEIGHT", b"DEPTH")), colorspace)
    mode = b"RGB" if header.channels == 3 else b"RGB_ALPHA"
    if fields.get(b"TUPLTYPE", mode) != mode:
        raise FormatError("PAM TUPLTYPE disagrees with DEPTH")
    raw = fp.read()
    if len(raw) != header.pixels * header.channels:
        raise FormatError("PAM raster length disagrees with header")
    return header, raw


def make_pam(width, height, channels, raw):
    kind = "RGB_ALPHA" if channels == 4 else "RGB"
    return (f"P7\nWIDTH {width}\nHEIGHT {height}\nDEPTH {channels}\nMAXVAL 255\n"
            f"TUPLTYPE {kind}\nENDHDR\n").encode() + raw


def decode_pam(data):
    header, rgba = decode(data)
    depth = header.channels
    if depth == 3 and rgba[3::4].count(255) == header.pixels:
        raw = bytearray(3 * header.pixels)
        for channel in range(3):
            raw[channel::3] = rgba[channel::4]
    else:
        raw = rgba
        depth = 4
    return make_pam(header.width, header.height, depth, raw)


def save(path, data):
    name = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as fp:
            name = fp.name
            fp.write(data)
        os.replace(name, path)
    finally:
        if name is not None:
            Path(name).unlink(missing_ok=True)


def measure(data, header):
    totals = {op: {"chunks": 0, "bytes": 0, "pixels": 0} for op in OPS}
    collisions = 0
    for event in events(data, header):
        bucket = totals[event.op]
        bucket["chunks"] += 1
        bucket["bytes"] += event.size
        bucket["pixels"] += event.count
        collisions += event.collision
    return {"width": header.width, "height": header.height, "channels": header.channels,
            "colorspace": header.colorspace, "pixels": header.pixels, "file_bytes": len(data),
            "chunks": sum(bucket["chunks"] for bucket in totals.values()),
            "header_bytes": HEADER.size, "marker_bytes": len(END),
            "payload_bytes": len(data)-HEADER.size-len(END), "collisions": collisions, "ops": totals}


def record(event, data):
    return {"type": "chunk", "op": event.op, "byte_span": [event.byte, event.byte+event.size],
            "pixel_span": [event.pixel, event.pixel+event.count],
            "hex": data[event.byte:event.byte+event.size].hex(), "before": event.before,
            "after": event.after, "rgb_delta": event.deltas or None,
            "write_slot": event.write_slot, "prior_value": event.prior_value,
            "prior_pixel": event.prior_pixel, "collision": event.collision,
            "read_slot": event.read_slot, "read_pixel": event.read_pixel}


def show_chunk(item):
    lo, hi = item["byte_span"]
    first, end = item["pixel_span"]
    prev, after = (bytes(item[x]).hex() for x in ("before", "after"))
    detail = []
    if item["rgb_delta"]:
        detail.append("Δrgb=" + ",".join(map(str, item["rgb_delta"])))
    if item["read_slot"] is not None:
        source = "initial" if item["read_pixel"] is None else f"pixel {item['read_pixel']}"
        detail.append(f"read[{item['read_slot']}] from {source}")
    prior = item["prior_pixel"]
    if item["collision"]:
        detail.append(f"evicted {bytes(item['prior_value']).hex()} from pixel {prior}")
    print(f"[{lo},{hi})\t[{first},{end})\t{item['op']} {item['hex']}\t{prev} → {after}"
          f"\twrite[{item['write_slot']}] {' '.join(detail)}")


def framing(offset, data):
    # Boundaries are absolute file offsets. Chunk attribution is handled by events().
    fields = (("magic", 0, 4), ("width", 4, 8), ("height", 8, 12),
              ("channels", 12, 13), ("colorspace", 13, 14),
              ("end_marker", len(data)-8, len(data)))
    for name, start, end in fields:
        if start <= offset < end:
            return {"type": "framing", "field": name, "byte_span": [start,end],
                    "hex": data[start:end].hex(), "pixel_span": None}


def inspect(args, data):
    header = read_header(data)
    totals = measure(data, header)
    if args.pixel is not None and not 0 <= args.pixel < header.pixels:
        raise FormatError("pixel ordinal outside image")
    if args.byte is not None and not 0 <= args.byte < len(data):
        raise FormatError("byte offset outside file")
    if args.slot is not None and not 0 <= args.slot < 64:
        raise FormatError("cache slot outside 0..63")
    if args.jsonl:
        print(json.dumps({"type": "summary", **totals}))
    else:
        print(f"{header.width} × {header.height} | {header.channels} channels | colorspace {header.colorspace}")
        print(f"{len(data)} bytes = 14 header bytes + {totals['payload_bytes']} payload bytes + 8 end-marker bytes")
        print(f"{totals['chunks']} chunks | {header.pixels} pixels | {totals['collisions']} cache evictions")
        print("opcode   chunks    bytes   pixels")
        for op, bucket in totals["ops"].items():
            print(f"{op:7} {bucket['chunks']:7} {bucket['bytes']:8} {bucket['pixels']:8}")
    if args.summary:
        return
    if args.byte is not None:
        field = framing(args.byte, data)
        if field is not None:
            if args.jsonl:
                print(json.dumps(field))
            else:
                lo, hi = field["byte_span"]
                print(f"[{lo},{hi}) {field['field']} {field['hex']} (0 raster pixels)")
            return
    if not args.jsonl:
        print("file bytes\traster pixels\tchunk\tprevious → result (RGBA)\tcache")
    for event in events(data, header):
        if args.pixel is not None and not event.pixel <= args.pixel < event.pixel + event.count:
            continue
        if args.byte is not None and not event.byte <= args.byte < event.byte + event.size:
            continue
        if args.slot is not None and args.slot not in (event.write_slot, event.read_slot):
            continue
        item = record(event, data)
        if args.jsonl:
            print(json.dumps(item))
        else:
            show_chunk(item)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    enc = sub.add_parser("encode", help="encode a portable PAM raster as QOI")
    enc.add_argument("source", type=Path)
    enc.add_argument("destination", type=Path)
    enc.add_argument("--colorspace", choices=(0, 1), type=int, default=0, help="0=sRGB, 1=linear")
    dec = sub.add_parser("decode", help="decode a QOI image to PAM, preserving alpha")
    dec.add_argument("source", type=Path)
    dec.add_argument("destination", type=Path)
    view = sub.add_parser("inspect", help="validate and explain a QOI stream")
    view.add_argument("source", type=Path)
    which = view.add_mutually_exclusive_group()
    which.add_argument("--summary", action="store_true", help="only show totals by opcode")
    which.add_argument("--pixel", type=int, metavar="N", help="locate zero-based row-major pixel N")
    which.add_argument("--byte", type=int, metavar="OFFSET", help="locate any byte, including frame fields")
    which.add_argument("--slot", type=int, metavar="S", help="trace reads and writes to cache slot S (0..63)")
    view.add_argument("--jsonl", action="store_true", help="write machine-readable JSON lines")
    args = parser.parse_args(argv)
    try:
        data = read_file(args.source)
        if args.action == "inspect":
            inspect(args, data)
        else:
            if args.source.resolve() == args.destination.resolve():
                raise FormatError("source and destination must differ")
            result = encode(*read_pam(data, args.colorspace)) if args.action == "encode" else decode_pam(data)
            save(args.destination, result)
    except (OSError, ValueError) as exc:
        print(f"opbook: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
