#!/usr/bin/env python3
"""Inventory strict four-channel, 31-slot ProTracker modules."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HEADER = 1084
PATTERN = 1024
MAX_SIZE = HEADER + 128 * PATTERN + 31 * 131070


class FormatError(ValueError):
    pass


def label(raw):
    # Escape control bytes, including terminal escapes, while retaining accented names.
    return "".join(c if c.isprintable() else f"\\x{ord(c):02x}"
                   for c in raw.rstrip(b"\0").decode("latin1"))


def inventory(data):
    if len(data) < HEADER or data[1080:1084] not in (b"M.K.", b"M!K!"):
        raise FormatError("expected a 31-slot, four-channel M.K. or M!K! module")
    order_count = data[950]
    if not 1 <= order_count <= 128:
        raise FormatError(f"invalid order count {order_count} at byte 950")
    table = list(data[952:1080])
    orders = table[:order_count]
    active_count = max(orders) + 1
    if active_count > 128:
        raise FormatError("an active order refers to a pattern above 127")

    samples = []
    for index in range(31):
        start = 20 + 30 * index
        words, finetune, volume, loop_start, loop_words = struct.unpack_from(">HBBHH", data, start + 22)
        samples.append(dict(slot=index + 1, name=label(data[start:start + 22]), size=2 * words,
                            finetune=(finetune & 7) - (finetune & 8), volume=volume,
                            loop_start=2 * loop_start, loop_size=2 * loop_words,
                            stored_refs=0, order_refs=0))
    sample_bytes = sum(s["size"] for s in samples)
    physical, remainder = divmod(len(data) - sample_bytes - HEADER, PATTERN)
    # Some editors store patterns referenced solely by the unused tail of the order table.
    # Only accept a boundary supported by both the table and the file's exact byte budget.
    if remainder or not 1 <= physical <= 128 or physical not in (active_count, max(table) + 1):
        raise FormatError(f"cannot reconcile order table, {sample_bytes} PCM bytes and file size {len(data)}"
                          " (truncation, extension or unsupported layout)")
    patterns = []
    issues = []
    for pattern_id in range(physical):
        offset = HEADER + pattern_id * PATTERN
        positions = [i for i, p in enumerate(orders) if p == pattern_id]
        counts = Counter()
        for cell in range(256):
            a, _, c, _ = data[offset + 4 * cell:offset + 4 * cell + 4]
            slot = (a & 0xF0) | (c >> 4)
            if slot > 31:
                raise FormatError(f"invalid slot {slot} at pattern {pattern_id}, row {cell // 4}, channel {cell % 4 + 1}")
            if slot:
                counts[slot] += 1
        for slot, count in counts.items():
            samples[slot - 1]["stored_refs"] += count
            samples[slot - 1]["order_refs"] += count * len(positions)
        patterns.append(dict(pattern=pattern_id, byte_range=[offset, offset + PATTERN], orders=positions,
                             references=[dict(slot=s, cells=n) for s, n in sorted(counts.items())]))
    cursor = HEADER + physical * PATTERN
    for s in samples:
        end = cursor + s["size"]
        s["byte_range"] = [cursor, end]
        s["loop_range"] = None
        if s["size"] >= 5 and data[cursor:cursor + 5] == b"ADPCM":
            raise FormatError(f"slot {s['slot']} has an ADPCM marker; raw PCM ranges unavailable")
        if s["loop_size"] > 2:
            lo = cursor + s["loop_start"]
            hi = lo + s["loop_size"]
            if hi > end:
                issues.append(dict(slot=s["slot"], issue="loop-outside-sample"))
            else:
                s["loop_range"] = [lo, hi]
        if s["stored_refs"] and not s["size"]:
            issues.append(dict(slot=s["slot"], issue="explicit-empty-slot"))
        if s["size"] and not s["order_refs"]:
            issues.append(dict(slot=s["slot"], issue="sample-without-ordered-reference"))
        if s["volume"] > 64:
            issues.append(dict(slot=s["slot"], issue="volume-above-64"))
        cursor = end
    return dict(schema=1, title=label(data[:20]), signature=data[1080:1084].decode(),
                bytes=len(data), sha256=sha256(data).hexdigest(), orders=orders,
                patterns=patterns, samples=samples, findings=issues)


def span(pair):
    return f"[{pair[0]},{pair[1]})" if pair else "—"


def render(report):
    lines = [f"{report['title']}  |  {report['signature']}  |  {report['bytes']} bytes",
             f"SHA-256 {report['sha256']}",
             f"{len(report['orders'])} orders · {len(report['patterns'])} stored patterns",
             "", "PATTERN  FILE BYTES        ORDER POSITIONS   EXPLICIT SLOT × CELLS"]
    for p in report["patterns"]:
        positions = ",".join(map(str, p["orders"])) or "—"
        refs = " ".join(f"{r['slot']:02}×{r['cells']}" for r in p["references"]) or "—"
        lines.append(f"{p['pattern']:>7}  {span(p['byte_range']):<16}  {positions:<16}  {refs}")
    lines.extend(["", "SLOT  PCM FILE BYTES    LOOP FILE BYTES   CELLS  ORDER-CELLS  NAME"])
    for s in report["samples"]:
        if s["size"] or s["name"] or s["stored_refs"] or s["loop_size"] > 2:
            lines.append(f"{s['slot']:>4}  {span(s['byte_range']):<16}  {span(s['loop_range']):<16}  "
                         f"{s['stored_refs']:>5}  {s['order_refs']:>11}  {s['name']}")
    lines.append("")
    lines.extend(f"slot {i['slot']:02}: {i['issue']}" for i in report["findings"])
    if not report["findings"]:
        lines.append("No inventory findings.")
    return "\n".join(lines)


def inspect_slot(data, report, slot):
    occurrences = []
    for pattern in report["patterns"]:
        start = pattern["byte_range"][0]
        for cell in range(256):
            offset = start + 4 * cell
            a, b, c, d = data[offset:offset + 4]
            if ((a & 0xf0) | (c >> 4)) == slot:
                occurrences.append(dict(pattern=pattern["pattern"], row=cell // 4, channel=cell % 4 + 1,
                                        orders=pattern["orders"], byte_offset=offset, raw=data[offset:offset+4].hex(),
                                        period=((a & 15) << 8) | b, effect=c & 15, argument=d))
    return dict(sha256=report["sha256"], instrument=report["samples"][slot-1], occurrences=occurrences)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path)
    parser.add_argument("--json", action="store_true", help="export all 31 slots as machine-readable JSON")
    parser.add_argument("--slot", type=int, choices=range(1, 32), metavar="1..31",
                        help="write JSON evidence for each cell explicitly naming this instrument")
    args = parser.parse_args()
    try:
        with args.module.open("rb") as source:
            data = source.read(MAX_SIZE + 1)
        if len(data) > MAX_SIZE:
            raise FormatError("file exceeds maximum supported raw MOD geometry")
        report = inventory(data)
        if args.slot is not None:
            print(json.dumps(inspect_slot(data, report, args.slot), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
    except (OSError, FormatError) as error:
        print(f"paula-map: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
