"""Read variation metadata from stand-alone OpenType sfnt files."""
import bisect
import locale
import math
import re
import struct


class FontError(ValueError):
    """Input cannot be interpreted unambiguously by this inspector."""


class Table:
    def __init__(self, data, tag):
        self.data = memoryview(data)
        self.tag = tag

    def slice(self, offset, size):
        if offset < 0 or size < 0 or offset + size > len(self.data):
            raise FontError(f"{self.tag}: {size} bytes at offset {offset} exceed table bounds")
        return self.data[offset:offset + size]

    def read(self, offset, fmt):
        spec = struct.Struct(">" + fmt)
        return spec.unpack(self.slice(offset, spec.size))


def directory(data):
    root = Table(data, "sfnt")
    signature, count = root.read(0, "4sH")
    if signature not in (b"\0\1\0\0", b"OTTO"):
        raise FontError("expected a stand-alone TrueType or OpenType sfnt")
    end = 12 + count * 16
    root.slice(0, end)
    tables = {}
    for i in range(count):
        tag, _, start, size = root.read(12 + i * 16, "4sIII")
        if tag in tables or (size and start < end):
            raise FontError(f"sfnt: duplicate or overlapping directory entry {tag!r}")
        tables[tag] = Table(root.slice(start, size), tag.decode("ascii", "replace"))
    if b"fvar" not in tables:
        raise FontError("no fvar table; this face has no declared variation axes")
    if b"name" not in tables:
        raise FontError("missing required name table")
    return tables


def issue(findings, code, location, detail, severity="error"):
    findings.append(dict(code=code, location=location, detail=detail, severity=severity))


def parse_names(table, findings):
    version, count, storage = table.read(0, "HHH")
    if version not in (0, 1):
        raise FontError(f"name: unsupported version {version}")
    record_end = 6 + 12 * count
    table.slice(0, record_end)
    tag_count = table.read(record_end, "H")[0] if version == 1 else 0
    header_end = record_end + (2 + 4 * tag_count if version == 1 else 0)
    if not header_end <= storage <= len(table.data):
        raise FontError("name: invalid string storage offset")

    def string(offset, size, codec):
        return bytes(table.slice(storage + offset, size)).decode(codec)

    tags = []
    for n in range(tag_count):
        length, start = table.read(record_end + 2 + n * 4, "HH")
        try:
            tags.append(string(start, length, "utf-16-be"))
        except UnicodeDecodeError as exc:
            raise FontError(f"name: invalid language tag {n}") from exc

    names = {}
    for n in range(count):
        platform, encoding, lang, ident, length, start = table.read(6 + n * 12, "6H")
        table.slice(storage + start, length)
        label = f"name[{n}]"
        language = None
        if lang >= 0x8000:
            if lang - 0x8000 >= len(tags):
                issue(findings, "unknown-language-tag", label, f"language ID {lang} has no tag record")
                continue
            language = tags[lang - 0x8000]
        elif platform == 3:
            language = locale.windows_locale.get(lang, "").replace("_", "-") or None
        elif platform == 1 and lang == 0:
            language = "en"
        if platform == 0 or (platform == 3 and encoding in (0, 1, 10)):
            codec = "utf-16-be"
        elif platform == 3 and encoding in (3, 4, 5):
            codec = {3: "gbk", 4: "big5", 5: "cp949"}[encoding]
        elif platform == 1 and encoding == 0 and lang == 0:
            codec = "mac_roman"
        else:
            issue(findings, "name-codec", label,
                  f"unsupported platform {platform}, encoding {encoding}, language {lang}", "warning")
            continue
        try:
            text = string(start, length, codec)
        except UnicodeDecodeError:
            issue(findings, "name-decode", label, f"invalid {codec} for name ID {ident}")
            continue
        names.setdefault(ident, []).append(dict(platform=platform, encoding=encoding,
                                               language_id=lang, language=language, text=text))
    return names


def read_fvar(table, findings):
    major, minor, offset, reserved, count, stride, n_instances, ins_stride = table.read(0, "8H")
    if (major, minor) != (1, 0):
        raise FontError(f"fvar: unsupported version {major}.{minor}")
    minimum = 4 + 4 * count
    if not count or stride != 20 or offset < 16 or ins_stride not in (minimum, minimum + 2):
        raise FontError("fvar: invalid axis count, record size or data offset")
    if reserved != 2:
        issue(findings, "fvar-reserved", "fvar", "reserved header field must be 2")
    table.slice(offset, count * stride + n_instances * ins_stride)
    axes = []
    tags = set()
    for i in range(count):
        tag, low, default, high, flags, name = table.read(offset + i * stride, "4siiiHH")
        if not all(32 <= c <= 126 for c in tag):
            raise FontError(f"fvar: invalid axis tag at index {i}")
        tag = tag.decode("ascii")
        if tag in tags:
            raise FontError(f"fvar: duplicate axis tag {tag}")
        tags.add(tag)
        loc = f"fvar.axis[{i}]"
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]* *", tag):
            issue(findings, "axis-tag", loc, f"{tag!r}: expected letters and digits with trailing padding")
        if not low <= default <= high:
            issue(findings, "axis-range", loc, f"{tag}: expected min <= default <= max")
        if flags & ~1:
            issue(findings, "axis-flags", loc, f"reserved flag bits set: {flags:#06x}")
        axes.append(dict(tag=tag, minimum=low/65536, default=default/65536,
                         maximum=high/65536, hidden=bool(flags & 1), name_id=name, points=[]))
    instances = []
    offset += count * stride
    for i in range(n_instances):
        pos = offset + i * ins_stride
        name, flags = table.read(pos, "HH")
        if flags:
            issue(findings, "instance-flags", f"fvar.instance[{i}]", "reserved flags must be zero")
        coords = table.read(pos + 4, "i" * count)
        ps = table.read(pos + minimum, "H")[0] if ins_stride > minimum else 65535
        instances.append(dict(index=i, name_id=name, ps_name_id=None if ps == 65535 else ps,
                              coordinates={a["tag"]: v/65536 for a,v in zip(axes, coords)}))
    return axes, instances


def read_avar(table, axes, findings):
    major, minor, reserved, count = table.read(0, "4H")
    if (major, minor) != (1, 0):
        raise FontError(f"avar: unsupported version {major}.{minor}; requires a v1 segment map")
    if count != len(axes):
        raise FontError("avar: axis count differs from fvar")
    if reserved:
        issue(findings, "avar-reserved", "avar", "reserved header field must be zero")
    pos = 8
    for axis in axes:
        tag = axis["tag"]
        count, = table.read(pos, "H")
        records = table.slice(pos + 2, count*4)
        pos += 2 + count*4
        points = [(x/16384, y/16384) for x,y in struct.iter_unpack(">hh", records)]
        axis["points"] = points
        if not points:
            continue
        loc = f"avar.{tag}"
        if not {(-1,-1), (0,0), (1,1)} <= set(points):
            issue(findings, "avar-anchors", loc, "missing a required identity anchor")
        if any(abs(x)>1 or abs(y)>1 for x,y in points):
            issue(findings, "avar-range", loc, "mapping coordinate outside [-1,1]")
        if any(a[0] >= b[0] or a[1] > b[1] for a,b in zip(points, points[1:])):
            issue(findings, "avar-order", loc, "from values must increase and to values cannot decrease")


def inspect_font(data):
    tables = directory(data)
    findings = []
    axes, instances = read_fvar(tables[b"fvar"], findings)
    names = parse_names(tables[b"name"], findings)
    if b"avar" in tables:
        read_avar(tables[b"avar"], axes, findings)
    def check_name(ident, specials, loc):
        if ident not in specials and not 256 <= ident <= 32767:
            issue(findings, "name-id-range", loc, f"invalid name ID {ident}")
        if not names.get(ident):
            issue(findings, "missing-name", loc, f"name ID {ident} has no readable record")

    for axis in axes:
        check_name(axis["name_id"], (), f'fvar.{axis["tag"]}')
    defaults = {a["tag"]: a["default"] for a in axes}
    seen = {}
    for inst in instances:
        coords = inst["coordinates"]
        loc = f'fvar.instance[{inst["index"]}]'
        check_name(inst["name_id"], (2, 17), loc)
        if inst["ps_name_id"] is not None:
            check_name(inst["ps_name_id"], (6,), loc + ".postscript")
        if coords != defaults and (inst["name_id"] in (2,17) or inst["ps_name_id"] == 6):
            issue(findings, "nondefault-name-id", loc, "default name ID on a nondefault instance", "warning")
        for a in axes:
            if not a["minimum"] <= coords[a["tag"]] <= a["maximum"]:
                issue(findings, "instance-range", loc, f'{a["tag"]} coordinate outside axis range')
        for rec in names.get(inst["name_id"], []):
            key = ("label", rec["platform"], rec["encoding"], rec["language_id"], rec["text"])
            first = seen.setdefault(key, inst["index"])
            if first != inst["index"]:
                issue(findings, "duplicate-instance-label", loc,
                      f"same localized label as instance {first} (language ID {rec['language_id']})", "warning")
        for key, value in [("coordinates", tuple(coords.values())), ("name", inst["name_id"]),
                           ("postscript", inst["ps_name_id"])]:
            if value is None:
                continue
            if (key, value) in seen:
                issue(findings, "duplicate-instance-" + key, loc,
                      f"shared with instance {seen[key,value]}", "warning")
            else:
                seen[key,value] = inst["index"]
    # Include only release metadata used by the report; preserve all readable localizations.
    used = {1,2,6,16,17} | {a["name_id"] for a in axes}
    used.update(i[k] for i in instances for k in ("name_id","ps_name_id"))
    return dict(axes=axes, instances=instances, names={k:names[k] for k in sorted(names) if k in used},
                default_instance_record=next((i["index"] for i in instances
                                              if i["coordinates"] == defaults), None),
                has_avar=b"avar" in tables, findings=findings)


def display_name(report, ident, language="en"):
    records = report["names"].get(ident, [])
    def rank(record):
        tag = (record["language"] or "").lower()
        return (tag != language.lower(), tag.split("-")[0] != language.lower().split("-")[0],
                tag.split("-")[0] != "en", record["platform"] != 3)
    return min(records, key=rank)["text"] if records else f"[name ID {ident}]"


def ensure_mappable(report):
    for finding in report["findings"]:
        if finding["code"] in {"axis-tag", "axis-range", "avar-anchors", "avar-order", "avar-range"}:
            raise FontError(f"mapping unavailable: {finding['location']} {finding['code']}")


def map_location(report, values):
    axes = report["axes"]
    unknown = set(values) - {a["tag"] for a in axes}
    if unknown:
        raise FontError(f"unknown axis {sorted(unknown)[0]!r}")
    ensure_mappable(report)
    result = []
    for a in axes:
        tag = a["tag"]
        result.append(map_axis(a, values.get(tag, a["default"]), tag not in values))
    return result


def map_axis(a, user, defaulted=False):
    tag, lo, default, hi = (a[key] for key in ("tag","minimum","default","maximum"))
    if not math.isfinite(user):
        raise FontError(f"{tag}: coordinate must be finite")
    design = max(lo, min(hi, user))
    if design < default:
        linear = (design-default)/(default-lo)
    elif design > default:
        linear = (design-default)/(hi-default)
    else:
        linear = 0.0
    points = a["points"]
    mapped = linear
    if points:
        index = bisect.bisect_left(points, linear, key=lambda point: point[0])
        x1,y1 = points[index]
        if x1 == linear:
            mapped = y1
        else:
            x0,y0 = points[index - 1]
            mapped = y0 + (linear-x0)*(y1-y0)/(x1-x0)
    return dict(tag=tag, requested=user, design=design, clamped=user != design,
                defaulted=defaulted, normalized=linear, mapped=mapped)
