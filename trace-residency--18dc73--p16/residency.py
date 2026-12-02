"""Audit selected VCD declarations over an integer, half-open simulation window."""
import argparse
import csv
from dataclasses import dataclass
import fnmatch
import json
from itertools import groupby
from pathlib import Path
import re
import sys

STATES = "01XZU"
UNIT_FS = {"s": 10**15, "ms": 10**12, "us": 10**9, "ns": 10**6, "ps": 10**3, "fs": 1}
DIGITAL = set("wire reg tri tri0 tri1 triand trior trireg wand wor supply0 supply1 "
              "integer parameter time logic bit byte shortint int longint enum".split())
IGNORED = set("real realtime shortreal real_parameter event string".split())
DUMPS = {"$dumpvars", "$dumpon", "$dumpoff", "$dumpall"}


class Invalid(Exception):
    pass


@dataclass(frozen=True)
class Declaration:
    path: str
    indices: tuple
    digital: bool

    def bit(self, offset):
        index = self.indices[offset]
        return self.path if index is None else f"{self.path}[{index}]"


@dataclass(frozen=True)
class Event:
    tick: int
    line: int
    code: str
    value: str
    kind: str


def tokens(stream):
    for line, text in enumerate(stream, 1):
        for part in text.split():
            yield part, line


def take(iterator, line):
    try:
        return next(iterator)
    except StopIteration:
        raise Invalid(f"line {line}: unexpected end of file") from None


def fields(iterator, line):
    out = []
    while True:
        part, _ = take(iterator, line)
        if part == "$end":
            return out
        out.append(part)


def declaration(iterator, line, scope):
    kind, size, code, name = [take(iterator, line)[0] for _ in range(4)]
    suffix = "".join(fields(iterator, line))
    if kind not in DIGITAL | IGNORED:
        raise Invalid(f"line {line}: unsupported declaration {kind}")
    if not re.fullmatch("[0-9]+", size) or int(size) <= 0:
        raise Invalid(f"line {line}: invalid declaration width {size}")
    width = int(size)
    if not suffix and not name.startswith("\\"):
        attached = re.fullmatch(r"(.+?)(\[-?\d+(?::-?\d+)?\])", name)
        if attached:
            name, suffix = attached.groups()
    if suffix:
        match = re.fullmatch(r"\[(-?\d+)(?::(-?\d+))?\]", suffix)
        if not match:
            raise Invalid(f"line {line}: invalid bit range {suffix}")
        first = int(match[1])
        last = int(match[2]) if match[2] else first
        step = 1 if last >= first else -1
        indices = range(first, last + step, step)
        if len(indices) != width:
            raise Invalid(f"line {line}: range {suffix} contradicts width {width}")
    elif width == 1:
        indices = (None,)
    else:
        indices = range(width - 1, -1, -1)
    path = ".".join([*scope, name])
    return code, Declaration(path, tuple(indices), kind in DIGITAL)


def header(iterator):
    scope, declarations, bit_sources = [], {}, {}
    scale = None
    for token, line in iterator:
        if token == "$var":
            code, var = declaration(iterator, line, scope)
            also = declarations.setdefault(code, [])
            if also and (len(also[0].indices), also[0].digital) != (len(var.indices), var.digital):
                raise Invalid(f"line {line}: incompatible aliases for id {code}")
            for offset in range(len(var.indices)):
                bit_path = var.bit(offset)
                if bit_path in bit_sources:
                    previous_code, previous_line = bit_sources[bit_path]
                    raise Invalid(f"line {line}: overlapping bit {bit_path!r} for id {code!r}; "
                                  f"first declared for id {previous_code!r} on line {previous_line}")
                bit_sources[bit_path] = (code, line)
            also.append(var)
            continue
        if token not in {"$date", "$version", "$comment", "$scope", "$upscope",
                         "$timescale", "$enddefinitions"}:
            raise Invalid(f"line {line}: unsupported header token {token}")
        parts = fields(iterator, line)
        if token == "$scope":
            if len(parts) != 2:
                raise Invalid(f"line {line}: expected scope type and name")
            scope.append(parts[1])
        elif token == "$upscope":
            if not scope or parts:
                raise Invalid(f"line {line}: unmatched or malformed $upscope")
            scope.pop()
        elif token == "$timescale":
            match = re.fullmatch(r"(1|10|100)(s|ms|us|ns|ps|fs)", "".join(parts))
            if not match or scale is not None:
                raise Invalid(f"line {line}: invalid or repeated timescale")
            scale = (int(match[1]), match[2])
        elif token == "$enddefinitions":
            if parts or scope or scale is None:
                raise Invalid(f"line {line}: expected closed scopes and one timescale")
            return declarations, scale
    raise Invalid("missing $enddefinitions")


def choose(declarations, patterns):
    selected = {}
    matched = set()
    for code, aliases in declarations.items():
        if not aliases[0].digital:
            continue
        hits = {p for p in patterns if any(fnmatch.fnmatchcase(v.path, p) for v in aliases)}
        if hits or not patterns:
            selected[code] = aliases
            matched |= hits
    if set(patterns) - matched:
        raise Invalid("no digital signal matched: " + ", ".join(sorted(set(patterns) - matched)))
    if not selected:
        raise Invalid("no digital signals")
    return selected


def body(iterator, declarations, selected):
    tick, block, enabled = 0, None, True
    events = {code: [] for code in selected}
    for token, line in iterator:
        if token == "$comment":
            fields(iterator, line)
            continue
        if token.startswith("#"):
            if block or not re.fullmatch(r"#[0-9]+", token) or int(token[1:]) < tick:
                raise Invalid(f"line {line}: invalid or decreasing time {token}")
            tick = int(token[1:])
            continue
        if token in DUMPS:
            if block:
                raise Invalid(f"line {line}: nested dump block")
            block = token
            if block == "$dumpoff":
                enabled = False
                for code, aliases in selected.items():
                    unknown = "U" * len(aliases[0].indices)
                    events[code].append(Event(tick, line, code, unknown, "dumpoff"))
            elif block == "$dumpon":
                enabled = True
            continue
        if token == "$end":
            if not block:
                raise Invalid(f"line {line}: unmatched $end")
            block = None
            continue
        tag = token[0].upper()
        if tag in "01XZ" and len(token) > 1:
            value, code = tag, token[1:]
        elif tag in {"B", "R", "S"}:
            value, code = token[1:], take(iterator, line)[0]
        else:
            raise Invalid(f"line {line}: unsupported value {token!r}")
        if code not in declarations:
            raise Invalid(f"line {line}: undeclared id {code}")
        var = declarations[code][0]
        if not var.digital:
            continue
        width = len(var.indices)
        value = value.upper()
        if (tag in {"R", "S"} or not re.fullmatch("[01XZ]+", value)
                or len(value) > width or (tag != "B" and width != 1)):
            raise Invalid(f"line {line}: value {token!r} incompatible with width {width}")
        if code in selected:
            pad = value[0] if value[0] in "XZ" else "0"
            kind = (block or "$value")[1:] if enabled else "ignored_off"
            events[code].append(Event(tick, line, code, value.rjust(width, pad), kind))
    if block:
        raise Invalid(f"unterminated {block}")
    return events, tick


def percentages(part, whole):
    # Integer half-up rounding to two decimals also works for very large timestamps.
    hundredths = (part * 20000 + whole) // (2 * whole)
    return f"{hundredths // 100}.{hundredths % 100:02}"


def analyze(aliases, changes, start, end, mode):
    width = len(aliases[0].indices)
    segments = [[] for _ in range(width)]
    state = "U" * width
    onset = [0] * width
    source = [(None, "uninitialized")] * width
    activities = []
    for tick, group in groupby(changes, lambda event: event.tick):
        if tick >= end:
            break
        writes = list(group)
        effective = [event for event in writes if event.kind != "ignored_off"]
        last = effective[-1] if effective else None
        after = last.value if last else state
        if mode == "activity" and tick >= start:
            for index, event in enumerate(writes, 1):
                activities.append((tick, index, len(writes), event.line, event.kind,
                                   event.value, state, after))
        if last:
            for offset, (old, new) in enumerate(zip(state, after)):
                if old != new or (new == "U" and last.kind == "dumpoff"
                                  and source[offset][1] == "uninitialized"):
                    if tick > max(start, onset[offset]):
                        segments[offset].append((max(start, onset[offset]), tick, old,
                                                 onset[offset], *source[offset]))
                    onset[offset] = tick
                    source[offset] = (last.line, last.kind)
        state = after
    for offset, value in enumerate(state):
        segments[offset].append((max(start, onset[offset]), end, value, onset[offset],
                                 *source[offset]))
    return activities, segments


def window_tick(text, scale):
    """Map an integer tick or unit-suffixed decimal point to an exact VCD tick."""
    if re.fullmatch(r"[0-9]+", text):
        return int(text)
    match = re.fullmatch(r"([0-9]+)(?:\.([0-9]+))?(s|ms|us|ns|ps|fs)", text)
    if not match:
        raise Invalid(f"expected a nonnegative integer tick or time with unit, got {text!r}")
    whole, fraction, unit = match.groups()
    fraction = fraction or ""
    stride, native = scale
    count, remainder = divmod(int(whole + fraction) * UNIT_FS[unit],
                              10**len(fraction) * stride * UNIT_FS[native])
    if remainder:
        raise Invalid(f"window endpoint {text} does not align to a {stride}{native} tick")
    return count


def duration(ticks, scale, unit):
    """Format integer femtoseconds as a terminating decimal in the requested unit."""
    magnitude, native = scale
    divisor = UNIT_FS[unit]
    whole, fraction = divmod(ticks * magnitude * UNIT_FS[native], divisor)
    if not fraction:
        return str(whole)
    digits = str(fraction).zfill(len(str(divisor)) - 1).rstrip("0")
    return f"{whole}.{digits}"


def output(mode, selected, events, start, end, scale, display_unit=None):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    magnitude, native = scale
    unit = display_unit or native
    columns = {
        "summary": ["signal", "aliases", "id", "start_tick", "end_tick", "tick_size",
                    *[s + "_ticks" for s in STATES], *[s + "_" + unit for s in STATES],
                    "X_pct_window", "Z_pct_window", "U_pct_window"],
        "spans": ["signal", "aliases", "id", "start_tick", "end_tick", "state", "duration_ticks",
                  "duration_" + unit, "source_tick", "source_line", "source_kind"],
        "activity": ["signal", "aliases", "id", "tick", "sequence", "records_at_tick",
                     "source_line", "kind", "record_value", "before_tick", "after_tick"],
    }
    writer.writerow(columns[mode])
    for code, aliases in selected.items():
        acts, segments = analyze(aliases, events[code], start, end, mode)
        if mode == "activity":
            paths = [var.path for var in aliases]
            for row in acts:
                writer.writerow([paths[0], json.dumps(paths[1:]), code, *row])
            continue
        for offset, spans in enumerate(segments):
            paths = [var.bit(offset) for var in aliases]
            ident = [paths[0], json.dumps(paths[1:]), code]
            if mode == "spans":
                for begin, finish, state, origin, line, kind in spans:
                    length = finish - begin
                    writer.writerow([*ident, begin, finish, state, length, duration(length, scale, unit),
                                     origin if line is not None else "", line, kind])
            else:
                totals = {s: 0 for s in STATES}
                for begin, finish, state, *_ in spans:
                    totals[state] += finish - begin
                writer.writerow([*ident, start, end, f"{magnitude}{native}", *totals.values(),
                                 *[duration(n, scale, unit) for n in totals.values()],
                                 *[percentages(totals[s], end - start) for s in "XZU"]])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vcd", type=Path)
    parser.add_argument("--signal", action="append", default=[], metavar="GLOB",
                        help="case-sensitive shell pattern on full declaration path, repeatable")
    parser.add_argument("--start", default="0", help="inclusive tick or physical time, e.g. 2ns")
    parser.add_argument("--end", help="exclusive tick or physical time (default last timestamp)")
    parser.add_argument("--unit", choices=UNIT_FS, help="physical duration unit for summary and spans")
    parser.add_argument("--view", choices=["summary", "spans", "activity"], default="summary")
    args = parser.parse_args(argv)
    try:
        with args.vcd.open(encoding="ascii") as f:
            iterator = tokens(f)
            declarations, scale = header(iterator)
            selected = choose(declarations, args.signal)
            events, last_tick = body(iterator, declarations, selected)
        if args.unit and args.view == "activity":
            raise Invalid("--unit applies to duration columns in summary and spans")
        start = window_tick(args.start, scale)
        end = last_tick if args.end is None else window_tick(args.end, scale)
        if not 0 <= start < end <= last_tick:
            raise Invalid(f"window must satisfy 0 <= start < end <= last timestamp {last_tick}")
        output(args.view, selected, events, start, end, scale, args.unit)
    except (Invalid, OSError, ValueError) as exc:
        parser.exit(2, f"residency: {exc}\n")


if __name__ == "__main__":
    main()
