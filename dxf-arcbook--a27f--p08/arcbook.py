"""Read an ASCII DXF and measure the centre-lines of its direct LWPOLYLINE entities."""
import argparse
import codecs
from collections import Counter
from dataclasses import dataclass
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

MAX_BYTES = 16 * 1024 * 1024
MAX_LINE = 16384
MAX_PAIRS = 500000
MAX_VERTICES = 50000
UNITS = ("unitless", "in", "ft", "mi", "mm", "cm", "m", "km", "microinch",
         "mil", "yd", "angstrom", "nm", "um", "dm", "dam", "hm", "Gm", "au",
         "ly", "pc", "US survey ft", "US survey in", "US survey yd", "US survey mi")
NUMBER = re.compile(rb"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
HANDLE = re.compile(rb"[0-9a-fA-F]{1,16}")


class DrawingError(ValueError):
    pass


@dataclass(frozen=True)
class Tag:
    code: int
    raw: bytes
    line: int

    def error(self, message):
        return DrawingError(f"line {self.line}: {message}")


def tags(data):
    stream = io.BytesIO(data)
    line = 1
    while True:
        key = stream.readline(MAX_LINE + 1)
        if not key:
            return
        value = stream.readline(MAX_LINE + 1)
        if not value or max(len(key), len(value)) > MAX_LINE:
            raise DrawingError(f"line {line}: incomplete pair or oversized line")
        if (line + 1) // 2 > MAX_PAIRS:
            raise DrawingError("group pair limit exceeded")
        if not re.fullmatch(rb"[0-9]{1,4}", key.strip()):
            raise DrawingError(f"line {line}: invalid ASCII DXF group code")
        code = int(key.strip())
        if code != 999:
            yield Tag(code, value.strip(), line)
        line += 2


def records(data):
    first, fields = None, []
    for tag in tags(data):
        if tag.code == 0:
            if first:
                yield first, fields
            first, fields = tag, []
        elif first:
            fields.append(tag)
        else:
            raise tag.error("expected group 0")
    if first:
        yield first, fields


def integer(tag):
    if not re.fullmatch(rb"[+-]?\d{1,12}", tag.raw):
        raise tag.error(f"invalid integer for group {tag.code}")
    return int(tag.raw)


def real(tag):
    if len(tag.raw) > 128 or not NUMBER.fullmatch(tag.raw):
        raise tag.error(f"invalid real number for group {tag.code}")
    limit = 60 if tag.code == 42 else 80
    value = float(tag.raw)
    if value == 0:
        if any(c in b'123456789' for c in tag.raw.lower().split(b'e')[0]):
            raise tag.error("real number underflows")
    elif not 10.0**-limit <= abs(value) <= 10.0**limit:
        raise tag.error(f"group {tag.code} outside supported numerical range")
    return value


@dataclass
class Vertex:
    x: float
    line: int
    y: float | None = None
    bulge: float | None = None


def entity_fields(fields):
    # DXF 102 application-defined groups carry their own fields and handles.
    depth = 0
    for tag in fields:
        if tag.code == 102:
            if tag.raw.startswith(b'{'):
                depth += 1
            elif tag.raw == b'}':
                depth -= 1
                if depth < 0:
                    raise tag.error("unmatched application-data brace")
        elif not depth:
            yield tag
    if depth:
        raise DrawingError("unterminated application-data group")


def arc_area(chord, bulge, radius, sweep):
    """Circular segment area in drawing units squared, signed in traversal order."""
    if abs(bulge) < 0.04:
        u = bulge * bulge
        factor = 1/3 + u*(1/15 + u*(-1/105 + u*(1/315 - u/693)))
        return chord * chord * (bulge * factor)
    return radius * radius * (sweep - math.sin(sweep)) / 2


def measure_segment(a, b, origin):
    dx, dy = b.x - a.x, b.y - a.y
    chord = math.hypot(dx, dy)
    if not chord:
        raise DrawingError(f"line {a.line}: adjacent vertices coincide at binary64 precision")
    ox, oy = origin
    chord_area = ((a.x-ox)*(b.y-oy) - (a.y-oy)*(b.x-ox)) / 2
    bulge = a.bulge or 0.0
    sweep, radius, center, correction = 0.0, None, None, 0.0
    length = chord
    if bulge:
        sweep = 4 * math.atan(bulge)
        radius = chord / 4 * (abs(bulge) + 1/abs(bulge))
        # Positive offset is left of the directed chord.
        offset_factor = (1/bulge - bulge) / 4
        center = [a.x + dx/2 - dy*offset_factor, a.y + dy/2 + dx*offset_factor]
        length = radius * abs(sweep)
        correction = arc_area(chord, bulge, radius, sweep)
    return dict(start_ocs=[a.x, a.y], end_ocs=[b.x, b.y], vertex_lines=[a.line, b.line],
                bulge=bulge, kind="arc" if bulge else "line", center_ocs=center,
                radius=radius, sweep_radians=sweep, length=length,
                chord_area=chord_area, arc_area=correction, area_contribution=chord_area+correction)


def measure(fields, line, codec, remaining):
    vertices, attrs = [], {}
    for t in entity_fields(fields):
        if t.code == 10:
            if len(vertices) >= remaining:
                raise t.error("total vertex limit exceeded")
            vertices.append(Vertex(real(t), t.line))
        elif t.code in (20, 42):
            if not vertices:
                raise t.error("vertex field before X")
            name = "y" if t.code == 20 else "bulge"
            if getattr(vertices[-1], name) is not None:
                raise t.error(f"duplicate vertex {name}")
            setattr(vertices[-1], name, real(t))
        elif t.code in (5, 8, 38, 67, 70, 90, 210, 220, 230, 410):
            if t.code in attrs:
                raise t.error(f"duplicate group {t.code}")
            attrs[t.code] = t
    if 5 not in attrs or not HANDLE.fullmatch(attrs[5].raw):
        raise DrawingError(f"line {line}: missing or invalid entity handle")
    handle = attrs[5].raw.decode().upper()
    if 90 not in attrs or integer(attrs[90]) != len(vertices) or len(vertices) < 2:
        raise DrawingError(f"line {line}: vertex count mismatch or fewer than two vertices")
    for v in vertices:
        if v.y is None:
            raise DrawingError(f"line {v.line}: vertex missing Y")
    extrusion = ([real(attrs[k]) if k in attrs else 0.0 for k in (210, 220, 230)]
                 if attrs.keys() & {210, 220, 230} else [0., 0., 1.])
    if not any(extrusion):
        raise DrawingError(f"line {line}: invalid zero extrusion direction")
    closed = bool(integer(attrs[70]) & 1) if 70 in attrs else False
    origin = (vertices[0].x, vertices[0].y)
    segments = []
    for i in range(len(vertices) if closed else len(vertices)-1):
        row = measure_segment(vertices[i], vertices[(i+1) % len(vertices)], origin)
        segments.append(dict(number=i+1, **row))
    area = math.fsum(term for seg in segments for term in (seg['chord_area'], seg['arc_area']))
    return dict(handle=handle, source_line=line,
                layer=attrs[8].raw.decode(codec) if 8 in attrs else '0',
                layout=attrs[410].raw.decode(codec) if 410 in attrs else None,
                paperspace=bool(integer(attrs[67])) if 67 in attrs else False,
                closed=closed, vertex_count=len(vertices), extrusion=extrusion,
                elevation=real(attrs[38]) if 38 in attrs else 0.0, area_origin_ocs=origin,
                length=math.fsum(seg['length'] for seg in segments),
                signed_area=area if closed else None, segments=segments)


def header(fields):
    values = {}
    for i, tag in enumerate(fields[:-1]):
        if tag.code == 9 and tag.raw in (b'$INSUNITS', b'$ACADVER', b'$DWGCODEPAGE'):
            val = fields[i+1]
            if val.code != (70 if tag.raw == b'$INSUNITS' else (1 if tag.raw == b'$ACADVER' else 3)):
                raise tag.error("malformed header value")
            values[tag.raw] = val
    unit = integer(values[b'$INSUNITS']) if b'$INSUNITS' in values else None
    codec = 'cp1252'
    if b'$ACADVER' in values and values[b'$ACADVER'].raw >= b'AC1021':
        codec = 'utf8'
    elif b'$DWGCODEPAGE' in values:
        cp = values[b'$DWGCODEPAGE'].raw.decode('ascii')
        match = re.fullmatch(r'(?:ANSI_|DOS)(\d+)', cp)
        codec = 'cp' + match[1] if match else cp
        try:
            codecs.lookup(codec)
        except LookupError as exc:
            raise DrawingError(f"unsupported DXF encoding {cp!r}") from exc
    return unit, codec


def report(data, handle=None):
    if len(data) > MAX_BYTES or b'\x00' in data:
        raise DrawingError("expected text DXF of at most 16 MiB")
    section, ended, vertices, unit, codec = None, False, 0, None, 'cp1252'
    seen, handles, others, entities = set(), set(), Counter(), []
    for first, fields in records(data):
        typ = first.raw
        if ended:
            raise first.error("record after EOF")
        if typ == b'SECTION':
            if section is not None or not fields or fields[0].code != 2:
                raise first.error("invalid SECTION")
            section = fields[0].raw
            if section in seen:
                raise first.error("duplicate section")
            seen.add(section)
            if section == b'HEADER':
                unit, codec = header(fields[1:])
        elif typ == b'ENDSEC':
            if section is None or fields:
                raise first.error("invalid ENDSEC")
            section = None
        elif typ == b'EOF':
            if section is not None or fields:
                raise first.error("invalid EOF")
            ended = True
        elif section is None:
            raise first.error("entity outside section")
        elif section == b'ENTITIES':
            if typ != b'LWPOLYLINE':
                others[typ.decode('ascii')] += 1
                continue
            info = measure(fields, first.line, codec, MAX_VERTICES-vertices)
            vertices += info['vertex_count']
            if info['handle'] in handles:
                raise first.error(f"duplicate LWPOLYLINE handle {info['handle']}")
            handles.add(info['handle'])
            if handle is None or handle.upper() == info['handle']:
                entities.append(info)
    if not ended or b'ENTITIES' not in seen:
        raise DrawingError("missing ENTITIES section or EOF")
    if handle is not None and not entities:
        raise DrawingError(f"LWPOLYLINE handle {handle!r} not found")
    return dict(schema="arcbook/1", source_sha256=hashlib.sha256(data).hexdigest(),
                coordinate_system="entity OCS", insunits=unit,
                drawing_unit=UNITS[unit] if unit is not None and 0 <= unit < len(UNITS) else "unspecified",
                other_entity_counts=dict(others), entities=entities)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("--handle", help="select one hexadecimal DXF handle")
    args = parser.parse_args(argv)
    try:
        with args.drawing.open('rb') as stream:
            result = report(stream.read(MAX_BYTES+1), args.handle)
        print(json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2))
    except (ValueError, OSError, OverflowError) as exc:
        print(f"arcbook: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
