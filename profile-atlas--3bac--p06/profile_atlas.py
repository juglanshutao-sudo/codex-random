"""Profile Atlas — inspect the storage layout of a standalone ICC v2/v4 profile."""
import argparse
import codecs
import hashlib
from collections import defaultdict
import json
import struct
import sys

MAX_BYTES = 64 * 1024 * 1024
MAX_TAGS = 8192


def u32(data, offset):
    return struct.unpack_from(">I", data, offset)[0]


def signature(data):
    return "".join(chr(n) if 32 <= n <= 126 and n != 92 else f"\\x{n:02x}" for n in data)


def fixed(data, offset):
    return struct.unpack_from(">i", data, offset)[0] / 65536


def decode(data, kind):
    """Summarize known types. All offsets in this function are relative to the payload."""
    size = len(data)
    if kind == "chrm":
        if size < 12:
            raise ValueError("missing chromaticity channel count and colorant encoding")
        channels, encoding = struct.unpack_from(">HH", data, 8)
        if size != 12 + 8 * channels:
            raise ValueError("chromaticity count does not match tag size")
        pairs = [[u32(data, k) / 65536, u32(data, k + 4) / 65536]
                 for k in range(12, min(size, 36), 8)]
        return {"channels": channels, "encoding": encoding, "first_xy": pairs}
    if kind == "XYZ ":
        if size < 20 or (size - 8) % 12:
            raise ValueError("XYZ values must be complete triples")
        return {"triples": (size - 8) // 12, "first_xyz": [fixed(data, k) for k in (8, 12, 16)]}
    if kind == "sf32":
        if (size - 8) % 4:
            raise ValueError("incomplete fixed-point number")
        return {"count": (size - 8) // 4, "preview": [fixed(data, k) for k in range(8, min(size, 44), 4)]}
    if kind == "curv":
        if size < 12:
            raise ValueError("missing curve count")
        count = u32(data, 8)
        if size != 12 + 2 * count:
            raise ValueError(f"{count} curve entries require {12 + 2 * count} bytes, record declares {size}")
        if not count:
            return {"curve": "identity"}
        if count == 1:
            return {"curve": "gamma", "gamma": struct.unpack_from(">H", data, 12)[0] / 256}
        return {"curve": "sampled", "count": count, "first": struct.unpack_from(">H", data, 12)[0],
                "last": struct.unpack_from(">H", data, size - 2)[0]}
    if kind == "para":
        if size < 12:
            raise ValueError("missing parametric function number")
        fn = struct.unpack_from(">H", data, 8)[0]
        counts = (1, 3, 4, 5, 7)
        if fn >= len(counts) or size != 12 + 4 * counts[fn]:
            raise ValueError("unknown parametric function or wrong parameter count")
        return {"function": fn, "parameters": [fixed(data, k) for k in range(12, size, 4)]}
    if kind == "mluc":
        if size < 16:
            raise ValueError("missing localized string table")
        count, stride = struct.unpack_from(">II", data, 8)
        end = 16 + count * stride
        if not count or stride < 12 or end > size:
            raise ValueError("invalid localized string table")
        if count > 65536:
            raise ValueError("localized string count exceeds inspection limit of 65536")
        previews = []
        for i in range(count):
            lang, country, length, offset = struct.unpack_from(">2s2sII", data, 16 + i * stride)
            if length % 2 or offset < end or offset + length > size:
                raise ValueError(f"localized string {i} has an invalid range or odd byte length")
            if i < 3:
                preview_end = offset + min(length, 320)
                decoder = codecs.getincrementaldecoder("utf-16-be")(errors="replace")
                preview = decoder.decode(data[offset:preview_end], final=length <= 320)
                previews.append({"locale": signature(lang) + "-" + signature(country),
                                 "text": preview, "truncated": length > 320})
        return {"count": count, "previews": previews}
    if kind in ("desc", "text"):
        start = 8
        length = size - 8
        if kind == "desc":
            if size < 12:
                raise ValueError("missing ASCII description length")
            start, length = 12, u32(data, 8)
            if length > size - start:
                raise ValueError("description outside its tag")
        return {"ascii_preview": bytes(data[start:start+min(160, length)]).decode("ascii", "replace").rstrip("\0"),
                "truncated": length > 160}
    return None


def inspect(data):
    view = memoryview(data)
    tags = []
    blocks = []
    findings = []
    header = {"file_bytes": len(data)}
    report = {"format": 1, "header": header, "tags": tags, "blocks": blocks, "diagnostics": findings}

    def issue(code, detail, **where):
        findings.append(dict(code=code, detail=detail, **where))

    if len(data) < 132:
        issue("short_header", "need 128 header bytes and a four-byte tag count")
        return report
    declared = u32(data, 0)
    count = u32(data, 128)
    major = data[8]
    header.update(profile_bytes=declared, version=f"{major}.{data[9] >> 4}.{data[9] & 15}",
                  device_class=signature(data[12:16]), color_space=signature(data[16:20]),
                  pcs=signature(data[20:24]), tag_count=count)
    if data[36:40] != b"acsp":
        issue("bad_magic", "header bytes 36–39 must spell acsp")
    if major not in (2, 4):
        issue("unsupported_version", f"ICC major version {major} outside the supported v2/v4 scope")
    if declared != len(data):
        issue("file_size_mismatch", f"header declares {declared} bytes, input contains {len(data)}")
    table_end = 132 + 12 * count
    if table_end > min(len(data), declared):
        issue("truncated_table", f"{count} records require a table ending at {table_end}")
        return report
    if count > MAX_TAGS or len(data) > MAX_BYTES:
        issue("resource_limit", "input exceeds the documented inspection budget")
        return report

    ranges = defaultdict(list)
    seen = {}
    for i in range(count):
        pos = 132 + i * 12
        name, start, length = struct.unpack_from(">4sII", data, pos)
        end = start + length
        tag = dict(index=i, signature=signature(name), record_offset=pos, start=start, end=end, length=length, block=None)
        tags.append(tag)
        if name in seen:
            issue("duplicate_signature", "signature already used", tag=i, first=seen[name])
        else:
            seen[name] = i
        if start % 4:
            issue("unaligned", "payload offset must be a multiple of four", tag=i)
        if start < table_end:
            issue("directory_intrusion", f"payload starts before table end {table_end}", tag=i)
        if end > declared:
            issue("beyond_profile", f"end {end} exceeds header size {declared}", tag=i)
        if end > len(data):
            issue("beyond_file", f"end {end} exceeds physical size {len(data)}", tag=i)
        if length < 8:
            issue("short_payload", "tag needs a type signature and four reserved bytes", tag=i)
        if start >= table_end and end <= min(declared, len(data)) and length:
            ranges[start, end].append(i)

    # The furthest-reaching earlier interval witnesses intersection, including containment.
    frontier = None
    conflicted = set()
    for (start, end), members in sorted(ranges.items()):
        idx = len(blocks)
        block = dict(id=idx, start=start, end=end, members=members, type=None, value=None)
        blocks.append(block)
        for i in members:
            tags[i]["block"] = idx
        if frontier is not None and blocks[frontier]["end"] > start:
            conflicted.update((idx, frontier))
            issue("overlap", "distinct payload ranges intersect", blocks=[frontier, idx],
                  intersection=[start, min(end, blocks[frontier]["end"])])
        if frontier is None or end > blocks[frontier]["end"]:
            frontier = idx

    # Coverage uses the union of physical ranges. A corrupt record can leave an island
    # of unclaimed bytes; report that location even if another pair already intersects.
    if major == 4:
        cursor = table_end
        limit = min(declared, len(data))
        for b in blocks:
            if b["start"] > cursor:
                issue("layout_gap", "unreferenced bytes beyond required padding", span=[cursor, b["start"]])
            aligned_end = (b["end"] + 3) & ~3
            if b["id"] not in conflicted:
                if aligned_end > limit:
                    issue("missing_padding", "incomplete alignment padding", block=b["id"])
                elif any(view[b["end"]:aligned_end]):
                    issue("nonzero_padding", "alignment padding must be zero", block=b["id"])
            cursor = max(cursor, aligned_end)
        if cursor < limit:
            issue("layout_gap", "unreferenced trailing bytes", span=[cursor, limit])

        stored_id = data[84:100].hex()
        header["profile_id"] = {"stored": stored_id, "status": "unset"}
        if any(view[84:100]):
            header["profile_id"]["status"] = "unavailable"
            if declared <= len(data):
                hasher = hashlib.md5(usedforsecurity=False)
                for chunk in (view[:44], bytes(4), view[48:64], bytes(4), view[68:84],
                              bytes(16), view[100:declared]):
                    hasher.update(chunk)
                computed = hasher.hexdigest()
                matches = stored_id == computed
                header["profile_id"].update(computed=computed, status="match" if matches else "mismatch")
                if not matches:
                    issue("profile_id_mismatch", "computed v4 profile ID differs from header")

    for b in blocks:
        if b["id"] in conflicted or b["end"] - b["start"] < 8:
            continue
        payload = view[b["start"]:b["end"]]
        b["type"] = signature(payload[:4])
        # A shared allocation alone cannot establish that the payload suits each tag.
        for i in b["members"]:
            name = tags[i]["signature"]
            allowed = None
            if name in ("rXYZ", "gXYZ", "bXYZ", "wtpt", "bkpt", "lumi"):
                allowed = ("XYZ ",)
            elif name in ("rTRC", "gTRC", "bTRC", "kTRC"):
                allowed = ("curv", "para") if major == 4 else ("curv",)
            elif name == "chad":
                allowed = ("sf32",)
            elif name == "chrm":
                allowed = ("chrm",)
            if allowed is not None and b["type"] not in allowed:
                issue("tag_type_mismatch", f"{name} expects {allowed}, found {b['type']!r}", tag=i)
        if any(payload[4:8]):
            issue("reserved_bytes", "tag type reserved bytes must be zero", block=b["id"])
        try:
            b["value"] = decode(payload, b["type"])
        except ValueError as exc:
            issue("invalid_typed_data", str(exc), block=b["id"])
    return report


def render(report):
    header = report["header"]
    lines = [f"Profile Atlas  |  {header['file_bytes']} bytes"]
    if "version" in header:
        lines.append(f"ICC {header['version']}  {header['device_class']}  {header['color_space']} → {header['pcs']}")
    if "profile_id" in header:
        lines.append(f"Profile ID  {header['profile_id']['status']}")
    lines.append("row  tag   payload [start,end)    bytes  block  type  value")
    blocks = report["blocks"]
    for t in report["tags"]:
        b = blocks[t["block"]] if t["block"] is not None else None
        ref = f"#{b['id']}" if b else "—"
        kind = (b["type"] or "—") if b else "—"
        val = json.dumps(b["value"], ensure_ascii=True) if b and b["value"] is not None else ""
        lines.append(f"{t['index']:3}  {t['signature']:<4}  [{t['start']},{t['end']})  {t['length']:7}  {ref:>5}  {kind:<4}  {val}".rstrip())
    for b in blocks:
        if len(b["members"]) > 1:
            labels = ", ".join(f"{report['tags'][i]['signature']}({i})" for i in b["members"])
            lines.append(f"SHARED #{b['id']} [{b['start']},{b['end']})  {labels}")
    for d in report["diagnostics"]:
        loc = " ".join(f"{k}={v}" for k, v in d.items() if k not in ("code", "detail"))
        lines.append(f"! {d['code']} {loc}  {d['detail']}")
    lines.append(f"{len(report['tags'])} records • {len(blocks)} mapped blocks • {len(report['diagnostics'])} findings")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", help="standalone binary .icc or .icm file")
    parser.add_argument("--json", action="store_true", help="write a machine-readable report")
    args = parser.parse_args(argv)
    try:
        with open(args.profile, "rb") as src:
            data = src.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            parser.exit(2, "input exceeds 64 MiB inspection limit\n")
    except OSError as exc:
        parser.exit(2, f"{exc}\n")
    report = inspect(data)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return int(bool(report["diagnostics"]))


if __name__ == "__main__":
    sys.exit(main())
