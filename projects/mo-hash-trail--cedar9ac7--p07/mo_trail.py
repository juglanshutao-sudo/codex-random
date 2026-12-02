#!/usr/bin/env python3
"""Read GNU MO revision 0.0 and trace the two on-disk lookup mechanisms."""
import argparse
import json
import math
import struct
import sys
from collections import Counter
from dataclasses import dataclass
from email import policy
from email.parser import BytesHeaderParser
from pathlib import Path


class CatalogError(ValueError):
    pass


def gettext_hash(key):
    value = 0
    for byte in key:
        value = (value << 4) + byte
        high = value & 0xf0000000
        value = (value ^ (high >> 24)) & 0x0fffffff
    return value


@dataclass(frozen=True)
class Entry:
    original: bytes
    translation: bytes
    key: bytes
    original_offset: int
    translation_offset: int


class Catalog:
    def __init__(self, data):
        formats = {b'\xde\x12\x04\x95': '<', b'\x95\x04\x12\xde': '>'}
        if len(data) < 28 or data[:4] not in formats:
            raise CatalogError("expected a 28-byte GNU MO header with recognized magic")
        self.endian = formats[data[:4]]
        unpack = lambda fmt, pos: struct.unpack_from(self.endian + fmt, data, pos)
        version, n, self.orig, self.trans, size, self.hash_offset = unpack("6I", 4)
        if version:
            raise CatalogError(f"unsupported MO revision {version >> 16}.{version & 65535}; expected 0.0")

        def bounds(pos, length, label):
            if pos + length > len(data):
                raise CatalogError(f"{label} at byte {pos}, length {length} exceeds {len(data)} bytes")

        bounds(self.orig, 8*n, "original descriptors")
        bounds(self.trans, 8*n, "translation descriptors")
        if size:
            bounds(self.hash_offset, 4*size, "hash table")
        self.slots = unpack(f"{size}I", self.hash_offset) if size else ()

        def string_at(table, index, label):
            length, start = unpack("2I", table + 8*index)
            bounds(start, length + 1, f"{label}[{index}]")
            if data[start + length]:
                raise CatalogError(f"{label}[{index}] missing NUL at byte {start + length}")
            return data[start:start + length], start

        self.entries = []
        self.charset = "ascii"
        for i in range(n):
            original, op = string_at(self.orig, i, "original")
            translation, tp = string_at(self.trans, i, "translation")
            self.entries.append(Entry(original, translation, original.partition(b'\0')[0], op, tp))
            if not original:
                metadata = BytesHeaderParser(policy=policy.default).parsebytes(translation)
                declared = metadata.get_param("charset", header="Content-Type")
                if isinstance(declared, str) and declared.strip():
                    self.charset = declared.strip()

    def text(self, data):
        try:
            return data.decode(self.charset, errors="backslashreplace")
        except (LookupError, UnicodeError):
            return data.decode("ascii", errors="backslashreplace")

    def header(self):
        return {"revision": "0.0", "endian": "little" if self.endian == "<" else "big",
                "entries": len(self.entries), "original_table": self.orig,
                "translation_table": self.trans, "hash_table": self.hash_offset,
                "slots": len(self.slots), "charset": self.charset}

    def binary(self, key):
        low, high = 0, len(self.entries)
        path = []
        while low < high:
            middle = (low + high) // 2
            other = self.entries[middle].key
            path.append({"index": middle, "descriptor_offset": self.orig + 8*middle})
            if key == other:
                return {"status": "hit", "index": middle, "path": path}
            if key < other:
                high = middle
            else:
                low = middle + 1
        return {"status": "miss", "index": None, "path": path}

    def probe(self, key):
        size = len(self.slots)
        if size < 3:
            return {"status": "unavailable", "index": None, "path": []}
        h = gettext_hash(key)
        start = h % size
        step = 1 + h % (size - 2)
        period = size // math.gcd(step, size)
        path = []
        result = {"hash": h, "start": start, "step": step, "period": period,
                  "status": "cycle", "index": None, "path": path}
        pos = start
        for _ in range(period):
            item = self.slots[pos]
            path.append({"slot": pos, "offset": self.hash_offset + 4*pos, "word": item})
            if item == 0:
                result["status"] = "miss"
                break
            if item > len(self.entries):
                result["status"] = "invalid-slot"
                break
            if self.entries[item-1].key == key:
                result.update(status="hit", index=item-1)
                break
            pos = (pos + step) % size
        return result

    def detail(self, index):
        entry = self.entries[index]
        return {"index": index, "original_descriptor": self.orig + 8*index,
                "translation_descriptor": self.trans + 8*index,
                "original_offset": entry.original_offset, "original_length": len(entry.original),
                "translation_offset": entry.translation_offset, "translation_length": len(entry.translation),
                "original_hex": entry.original.hex(), "translation_hex": entry.translation.hex(),
                "original": [self.text(s) for s in entry.original.split(b'\0')],
                "forms": [self.text(s) for s in entry.translation.split(b'\0')]}

    def query(self, key):
        if b'\0' in key:
            raise CatalogError("query must be the singular lookup key without NUL")
        hashed = self.probe(key)
        binary = self.binary(key)
        use_hash = hashed["status"] != "unavailable"
        actual = hashed if use_hash else binary
        agrees = (hashed["status"], hashed["index"]) == (binary["status"], binary["index"])
        indices = sorted({a["index"] for a in (hashed, binary) if a["index"] is not None})
        return {"header": self.header(), "key": self.text(key), "key_hex": key.hex(),
                "hash": hashed, "binary": binary, "agree": agrees if use_hash else None,
                "selected_method": "hash" if use_hash else "binary", "status": actual["status"],
                "records": [self.detail(i) for i in indices]}

    def layout(self, limit=3):
        """Replay descriptor-order insertion using the exact capacity recorded on disk."""
        if limit < 0:
            raise CatalogError("limit must be nonnegative")
        size = len(self.slots)
        report = {"header": self.header(), "model": "descriptor-order insertion at disk capacity"}
        if size < 3:
            return dict(report, status="unavailable", reason="no usable disk hash table")
        for i in range(1, len(self.entries)):
            if self.entries[i-1].key >= self.entries[i].key:
                return dict(report, status="unreplayable", reason="lookup keys out of order or repeated", index=i)

        model = [0] * size
        costs = Counter()
        most = None
        for i, entry in enumerate(self.entries):
            h = gettext_hash(entry.key)
            slot = h % size
            step = 1 + h % (size - 2)
            period = size // math.gcd(size, step)
            trail = []
            for _ in range(period):
                trail.append({"slot": slot, "existing_word": model[slot]})
                if model[slot] == 0:
                    model[slot] = i + 1
                    break
                slot = (slot + step) % size
            else:
                return dict(report, status="unreplayable", reason="insertion orbit occupied", index=i,
                            key_hex=entry.key.hex(), trail=trail)
            costs[len(trail)] += 1
            if most is None or len(trail) > len(most["trail"]):
                most = {"index": i, "key": self.text(entry.key), "key_hex": entry.key.hex(), "trail": trail}

        mismatch_count = 0
        examples = []
        for slot, (expected, actual) in enumerate(zip(model, self.slots)):
            if expected != actual:
                mismatch_count += 1
                if len(examples) < limit:
                    examples.append({"slot": slot, "offset": self.hash_offset + 4*slot,
                                     "disk_word": actual, "replayed_word": expected})
        return dict(report, status="different" if mismatch_count else "match", different_slots=mismatch_count,
                    examples=examples, insertion_probe_histogram=dict(sorted(costs.items())),
                    worst_insertion=most)

    def audit(self):
        issues = []
        size = len(self.slots)
        if 0 < size < 3:
            issues.append({"issue": "undersized-hash", "slots": size})
        if size >= 3 and 0 not in self.slots:
            issues.append({"issue": "no-empty-slot"})
        seen = {}
        for slot, item in enumerate(self.slots):
            if item > len(self.entries):
                issues.append({"issue": "invalid-slot", "slot": slot, "word": item})
            elif item and item in seen:
                issues.append({"issue": "duplicate-pointer", "slot": slot, "other_slot": seen[item]})
            if item:
                seen[item] = slot
        probes = Counter()
        comparisons = Counter()
        for i, entry in enumerate(self.entries):
            if i and self.entries[i-1].key >= entry.key:
                issues.append({"issue": "keys-not-strictly-sorted", "index": i})
            binary = self.binary(entry.key)
            comparisons[len(binary["path"])] += 1
            if binary["index"] != i:
                issues.append({"issue": "binary-unreachable", "index": i, "found": binary["index"]})
            if size >= 3:
                probe = self.probe(entry.key)
                probes[len(probe["path"])] += 1
                if probe["index"] != i:
                    issues.append({"issue": "hash-unreachable", "index": i, "status": probe["status"],
                                   "found": probe["index"], "slots": [p["slot"] for p in probe["path"]]})
        return {"header": self.header(), "checked": len(self.entries), "issues": issues,
                "hash_probe_histogram": dict(sorted(probes.items())),
                "binary_comparison_histogram": dict(sorted(comparisons.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    query = sub.add_parser("query", help="trace one singular msgid")
    query.add_argument("file", type=Path)
    keys = query.add_mutually_exclusive_group(required=True)
    keys.add_argument("msgid", nargs="?")
    keys.add_argument("--hex", dest="raw", help="complete lookup key as bytes, including any context")
    query.add_argument("--context", help="gettext msgctxt, including an explicitly empty context")
    audit = sub.add_parser("audit", help="verify both indices against every physical entry")
    audit.add_argument("file", type=Path)
    layout = sub.add_parser("layout", help="replay GNU descriptor-order hash insertion at the stored capacity")
    layout.add_argument("file", type=Path)
    layout.add_argument("--limit", type=int, default=3, help="number of different slot words to print")
    args = parser.parse_args()
    try:
        catalog = Catalog(args.file.read_bytes())
        if args.action == "layout":
            report = catalog.layout(args.limit)
            code = 3 if report["status"] == "unreplayable" else 0
        elif args.action == "audit":
            report = catalog.audit()
            code = 3 if report["issues"] else 0
        else:
            if args.raw is None:
                message = args.msgid if args.context is None else args.context + "\x04" + args.msgid
                key = message.encode(catalog.charset)
            elif args.context is None:
                key = bytes.fromhex(args.raw)
            else:
                raise CatalogError("--hex already includes any context; omit --context")
            report = catalog.query(key)
            code = 3 if report["agree"] is False else int(report["status"] == "miss")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return code
    except (OSError, ValueError, LookupError) as exc:
        print(f"mo-trail: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
