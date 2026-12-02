"""Offline Motorola S-record merger. Run python3 mosaic.py --help."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

WIDTH = {0: 2, 1: 2, 2: 3, 3: 4, 5: 2, 6: 3, 7: 4, 8: 3, 9: 2}
HEX_LINE = re.compile(rb"S([012356789])((?:[0-9A-Fa-f]{2})+)")
DATA = (1, 2, 3)
COUNT = (5, 6)
END = (7, 8, 9)


class Invalid(ValueError):
    """Input or options would make the requested result ambiguous."""


def address(value):
    return f"0x{value:08X}"


@dataclass(frozen=True)
class Block:
    start: int
    data: bytes
    source: int
    line: int

    @property
    def end(self):
        return self.start + len(self.data)


def decode(raw):
    match = HEX_LINE.fullmatch(raw)
    if not match:
        raise Invalid("expected S0/S1/S2/S3/S5/S6/S7/S8/S9 and paired hex digits")
    kind = int(match[1])
    width = WIDTH[kind]
    body = bytes.fromhex(match[2].decode("ascii"))
    if body[0] != len(body) - 1 or body[0] < width + 1:
        raise Invalid("incorrect byte count for record type")
    if sum(body) & 255 != 255:
        raise Invalid("checksum mismatch")
    start = int.from_bytes(body[1:1 + width], "big")
    data = body[1 + width:-1]
    if kind in COUNT + END and data:
        raise Invalid("count and termination records must have no payload")
    if kind in DATA and start + len(data) > 1 << (width * 8):
        raise Invalid("payload crosses the record type's address boundary")
    return kind, start, data


def read_source(path, index):
    blocks = []
    entry = None
    count = None
    header = None
    sizes = defaultdict(int)
    digest = hashlib.sha256()
    data_records = 0
    with open(path, "rb") as source:
        for line, raw in enumerate(source, 1):
            digest.update(raw)
            raw = raw.rstrip(b"\r\n")
            if not raw:
                continue
            try:
                if len(raw) > 514:
                    raise Invalid("record exceeds 514 characters")
                kind, start, data = decode(raw)
                if entry is not None:
                    raise Invalid("record after termination")
                if kind == 0:
                    if sizes or start != 0:
                        raise Invalid("header must be first and have address zero")
                    header = data.hex().upper()
                elif kind in DATA:
                    if count is not None:
                        raise Invalid("data after count record")
                    if data:
                        blocks.append(Block(start, data, index, line))
                    data_records += 1
                elif kind in COUNT:
                    if count is not None or start != data_records:
                        raise Invalid(f"invalid count (expected one count of {data_records})")
                    count = start
                else:
                    widths = [WIDTH[k] for k in DATA if sizes.get(k)]
                    if widths and WIDTH[kind] != max(widths):
                        raise Invalid("termination width differs from widest data record type")
                    entry = {"address": address(start), "line": line}
                sizes[kind] += 1
            except Invalid as error:
                raise Invalid(f"{path}:{line}: {error}") from None
    if not blocks:
        raise Invalid(f"{path}: no addressable data bytes")
    info = {"id": index, "path": str(path), "sha256": digest.hexdigest(),
            "record_counts": {f"S{k}": n for k, n in sorted(sizes.items())},
            "header_hex": header, "entry": entry}
    return blocks, info


def interval(start, end):
    return {"start": address(start), "end_exclusive": address(end), "bytes": end - start}


def join(blocks):
    """Sweep only record boundaries. Never allocate the gaps between records."""
    events = defaultdict(list)
    for index, block in enumerate(blocks):
        events[block.start].append((index, True))
        events[block.end].append((index, False))
    boundaries = sorted(events)
    active = set()
    regions = []
    conflicts = []
    identical = 0
    for start, end in zip(boundaries, boundaries[1:]):
        for index, entering in events[start]:
            if entering:
                active.add(index)
            else:
                active.remove(index)
        if not active:
            continue
        if not regions or regions[-1][0] + len(regions[-1][1]) != start:
            regions.append((start, bytearray()))
        covering = [blocks[i] for i in sorted(active)]
        slices = [b.data[start - b.start:end - b.start] for b in covering]
        regions[-1][1].extend(slices[0])
        if len(slices) == 1:
            continue
        if all(s == slices[0] for s in slices[1:]):
            identical += end - start
            continue
        offset = 0
        while offset < end - start:
            agree = all(s[offset] == slices[0][offset] for s in slices[1:])
            if agree:
                identical += 1
                offset += 1
                continue
            first = offset
            offset += 1
            while offset < end - start and any(s[offset] != slices[0][offset] for s in slices[1:]):
                offset += 1
            witnesses = [{"source": b.source, "line": b.line, "hex": s[first:offset].hex().upper()}
                         for b, s in zip(covering, slices)]
            conflicts.append({**interval(start + first, start + offset), "witnesses": witnesses})
    return regions, identical, conflicts


def record(kind, start, data=b""):
    addr = start.to_bytes(WIDTH[kind], "big")
    body = bytes([len(addr) + len(data) + 1]) + addr + data
    return f"S{kind}" + (body + bytes([~sum(body) & 255])).hex().upper()


def output_width(regions, entry, chunk, bits):
    last = max(regions[-1][0] + len(regions[-1][1]) - 1, entry or 0)
    width = max(2, (last.bit_length() + 7) // 8) if bits == "auto" else int(bits) // 8
    if last >= 1 << (width * 8):
        raise Invalid(f"address {address(last)} does not fit {width * 8} bits")
    if not 1 <= chunk <= 254 - width:
        raise Invalid(f"--record-bytes must be 1..{254 - width} for {width * 8} bits")
    return width


def export(regions, entry, chunk, bits):
    width = output_width(regions, entry, chunk, bits)
    lines = [record(0, 0, b"ADDRESS MOSAIC")]
    for start, data in regions:
        for offset in range(0, len(data), chunk):
            lines.append(record(width - 1, start + offset, data[offset:offset + chunk]))
    n = len(lines) - 1
    if n > 0xFFFFFF:
        raise Invalid("output record count exceeds S6 capacity")
    lines.append(record(5 if n < 0x10000 else 6, n))
    if entry is not None:
        lines.append(record(11 - width, entry))
    return ("\n".join(lines) + "\n").encode("ascii")


def analyze(paths, entry_option):
    blocks, sources = [], []
    for i, path in enumerate(paths):
        fragments, info = read_source(path, i + 1)
        blocks.extend(fragments)
        sources.append(info)
    regions, identical, conflicts = join(blocks)
    entries = {int(s["entry"]["address"], 16) for s in sources if s["entry"]}
    entry = entry_option
    if entry is None and len(entries) == 1:
        entry = next(iter(entries))
    entry_conflict = entry is None and len(entries) > 1
    report = {"schema": "address-mosaic/1", "status": "conflict" if conflicts or entry_conflict else "clean",
              "sources": sources, "entry": address(entry) if entry is not None else None,
              "entry_policy": "explicit" if entry_option is not None else "consensus",
              "entry_conflict": entry_conflict, "mapped_bytes": sum(len(data) for _, data in regions),
              "identical_overlap_bytes": identical,
              "conflicting_bytes": sum(c["bytes"] for c in conflicts),
              "ranges": [interval(start, start + len(data)) for start, data in regions],
              "conflicts": conflicts}
    return regions, entry, report


def compare_regions(expected, actual):
    """Report addresses present in one image or containing different bytes."""
    cuts = sorted({n for ranges in (expected, actual) for start, data in ranges
                   for n in (start, start + len(data))})
    mismatches = []
    positions = [0, 0]
    for start, end in zip(cuts, cuts[1:]):
        parts = []
        for side, spans in enumerate((expected, actual)):
            i = positions[side]
            while i < len(spans) and spans[i][0] + len(spans[i][1]) <= start:
                i += 1
            positions[side] = i
            part = None
            if i < len(spans) and spans[i][0] <= start:
                base, data = spans[i]
                part = memoryview(data)[start - base:end - base]
            parts.append(part)
        left, right = parts
        if left == right:
            continue
        if left is None or right is None:
            kind = "extra" if left is None else "missing"
            mismatches.append({**interval(start, end), "kind": kind})
            continue
        first = None
        for offset, (a, b) in enumerate(zip(left, right)):
            if a != b and first is None:
                first = offset
            if a == b and first is not None:
                mismatches.append({**interval(start + first, start + offset), "kind": "changed"})
                first = None
        if first is not None:
            mismatches.append({**interval(start + first, end), "kind": "changed"})
    return mismatches


def compare_image(expected, entry, candidate):
    actual, actual_entry, details = analyze([candidate], None)
    if details["status"] != "clean":
        raise Invalid(f"{candidate}: internally contradictory image; audit this file separately")
    changes = compare_regions(expected, actual)
    return {"path": str(candidate), "sha256": details["sources"][0]["sha256"],
            "match": not changes and entry == actual_entry, "entry": details["entry"],
            "entry_match": entry == actual_entry, "differing_bytes": sum(c["bytes"] for c in changes),
            "differences": changes}


def publish(outputs):
    """Stage all files before installing the image, then its audit."""
    with ExitStack() as stack:
        staged = []
        for path, data in outputs:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".mosaic-", delete=False) as temp:
                name = Path(temp.name)
                stack.callback(name.unlink, missing_ok=True)
                temp.write(data)
                temp.flush()
                os.fsync(temp.fileno())
            staged.append((name, path))
        for name, path in staged:
            os.replace(name, path)


def check_paths(inputs, destinations):
    for index, dest in enumerate(destinations):
        for other in inputs + destinations[:index]:
            if dest.resolve() == other.resolve() or (dest.exists() and other.exists() and dest.samefile(other)):
                raise Invalid(f"destination {dest} aliases {other}")
        if dest.is_dir():
            raise Invalid(f"destination {dest} is a directory")


def show(report):
    print(f"{report['status'].upper()}  {report['mapped_bytes']} mapped bytes in "
          f"{len(report['ranges'])} range(s), {report['identical_overlap_bytes']} identical overlap, "
          f"{report['conflicting_bytes']} conflicting")
    for span in report["ranges"][:12]:
        print(f"  [{span['start']}, {span['end_exclusive']})  {span['bytes']} bytes")
    for conflict in report["conflicts"][:12]:
        print(f"  conflict at {conflict['start']} ({conflict['bytes']} bytes)")
        for w in conflict["witnesses"]:
            source = report["sources"][w["source"] - 1]
            print(f"    {source['path']}:{w['line']}  {w['hex']}")
    if len(report["ranges"]) > 12 or len(report["conflicts"]) > 12:
        print("  Summary limited to 12 ranges and 12 conflicts. --report stores all entries.")
    if report["entry_conflict"]:
        print("  Execution start addresses differ. Review inputs and select --entry ADDRESS.")
        for s in report["sources"]:
            if s["entry"]:
                print(f"    {s['path']}:{s['entry']['line']}  {s['entry']['address']}")
    else:
        print(f"  execution start {report['entry'] or '(unspecified)'}")


def parse_entry(value):
    try:
        result = int(value, 0)
    except ValueError:
        raise argparse.ArgumentTypeError("use a decimal or 0x-prefixed address") from None
    if not 0 <= result <= 0xFFFFFFFF:
        raise argparse.ArgumentTypeError("address must fit 32 bits")
    return result


def main(args=None):
    parser = argparse.ArgumentParser(description="Audit and merge sparse Motorola S-record fragments.")
    parser.add_argument("inputs", nargs="+", type=Path, help="one S-record block per file")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--compare", type=Path, help="compare mapped bytes and entry against an existing image")
    actions.add_argument("-o", "--output", type=Path, help="write the merged S-record file on a clean audit")
    parser.add_argument("--report", type=Path, help="write full JSON audit including byte witnesses")
    parser.add_argument("--entry", type=parse_entry, help="choose execution address explicitly, e.g. 0x1000")
    parser.add_argument("--width", choices=["auto", "16", "24", "32"], help="output address bits")
    parser.add_argument("--record-bytes", type=int, help="maximum data bytes per output record")
    options = parser.parse_args(args)
    try:
        if not options.output and (options.width is not None or options.record_bytes is not None):
            raise Invalid("--width and --record-bytes require an output file (-o)")
        check_paths(options.inputs + ([options.compare] if options.compare else []), [p for p in [options.output, options.report] if p is not None])
        regions, entry, report = analyze(options.inputs, options.entry)
        outputs = []
        if options.output:
            chunk = 32 if options.record_bytes is None else options.record_bytes
            bits = options.width or "auto"
            if report["status"] == "clean":
                image = export(regions, entry, chunk, bits)
                report["output_sha256"] = hashlib.sha256(image).hexdigest()
                outputs.append((options.output, image))
            else:
                output_width(regions, entry, chunk, bits)
        if options.compare and report["status"] == "clean":
            match = compare_image(regions, entry, options.compare)
            report["comparison"] = match
            if not match["match"]:
                report["status"] = "different"
        if options.report:
            outputs.append((options.report, (json.dumps(report, indent=2) + "\n").encode("utf-8")))
        publish(outputs)
        show(report)
        if "comparison" in report:
            match = report["comparison"]
            print(f"  comparison {match['path']}: {match['differing_bytes']} differing bytes, "
                  f"candidate entry {match['entry'] or '(unspecified)'}")
            for change in match["differences"][:12]:
                print(f"    {change['kind']} [{change['start']}, {change['end_exclusive']})")
        return int(report["status"] != "clean")
    except (Invalid, OSError, RuntimeError) as error:
        print(f"address-mosaic: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
