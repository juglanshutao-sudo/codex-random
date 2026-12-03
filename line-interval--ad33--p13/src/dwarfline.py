"""Bounded ELF64 and DWARF32 version 5 line table reader (standard library)."""
from bisect import bisect_right
from dataclasses import asdict, dataclass, replace
import posixpath
import struct


class FormatError(ValueError):
    pass


class Reader:
    def __init__(self, data, start=0, end=None):
        self.data = data
        self.pos = start
        self.end = len(data) if end is None else end

    def reserve(self, n):
        start = self.pos
        if n < 0 or n > self.end - start:
            raise FormatError(f"truncated field at offset {start:#x}, need {n} bytes")
        self.pos += n
        return start

    def chunk(self, n):
        start = self.reserve(n)
        return Reader(self.data, start, self.pos)

    def uint(self, n):
        start = self.reserve(n)
        return int.from_bytes(self.data[start:self.pos], 'little')

    def string(self):
        end = self.data.find(b'\0', self.pos, self.end)
        if end < 0:
            raise FormatError(f"unterminated string at {self.pos:#x}")
        start = self.reserve(end + 1 - self.pos)
        return self.data[start:end].decode('utf-8', errors='surrogateescape')

    def leb(self, signed=False):
        result = 0
        for shift in range(0, 70, 7):
            byte = self.uint(1)
            result |= (byte & 127) << shift
            if byte < 128:
                if signed and byte & 64:
                    result -= 1 << (shift + 7)
                lo, hi = (-(1 << 63), 1 << 63) if signed else (0, 1 << 64)
                if lo <= result < hi:
                    return result
                break
        raise FormatError(f"LEB128 exceeds 64 bits near {self.pos:#x}")


def section_bytes(blob):
    if len(blob) < 64 or blob[:7] != b'\x7fELF\x02\x01\x01':
        raise FormatError("expected a little-endian ELF64 file")
    kind, machine, version = struct.unpack_from('<HHI', blob, 16)
    if kind not in (2, 3) or machine != 62 or version != 1:
        raise FormatError("expected a linked x86-64 ET_EXEC or ET_DYN ELF")
    offset = struct.unpack_from('<Q', blob, 40)[0]
    size, count, names = struct.unpack_from('<HHH', blob, 58)
    if not count or names == 0xffff:
        raise FormatError("missing or extended-numbered ELF section table")
    if size < 64 or offset + count * size > len(blob) or names >= count:
        raise FormatError("invalid ELF section table")
    entries = [struct.unpack_from('<IIQQQQ', blob, offset+i*size) for i in range(count)]

    def content(entry):
        start, length = entry[4:6]
        if start + length > len(blob):
            raise FormatError("ELF section exceeds file bounds")
        return blob[start:start+length]

    strings = content(entries[names])
    sections = {}
    for entry in entries:
        name = Reader(strings, entry[0]).string()
        if name in ('.debug_line', '.debug_line_str', '.debug_str'):
            if entry[2] & 0x800:
                raise FormatError(f"compressed section {name} is unsupported")
            if name in sections:
                raise FormatError(f"duplicate section {name}")
            sections[name] = content(entry)
        elif name == '.zdebug_line':
            raise FormatError("compressed .zdebug_line is unsupported")
    if '.debug_line' not in sections:
        raise FormatError("missing .debug_line")
    return sections


@dataclass(frozen=True)
class LoadSegment:
    index: int
    flags: int
    offset: int
    start: int
    file_end: int
    memory_end: int


class ExecutionMap:
    def __init__(self, loads):
        self.segments = loads
        self.loads = [p for p in loads if p.flags & 1]
        # Merge the coverage, while retaining the original headers for inspection.
        self.ranges = []
        for lo, hi in sorted((p.start, p.file_end) for p in self.loads if p.start < p.file_end):
            if self.ranges and lo <= self.ranges[-1][1]:
                self.ranges[-1] = (self.ranges[-1][0], max(hi, self.ranges[-1][1]))
            else:
                self.ranges.append((lo, hi))
        self.ends = [hi for lo, hi in self.ranges]

    def intersections(self, lo, hi):
        i = bisect_right(self.ends, lo)
        while i < len(self.ranges):
            start, end = self.ranges[i]
            if start >= hi:
                break
            yield max(lo, start), min(hi, end)
            i += 1


def execution_map(blob):
    # section_bytes has already checked ELF class, byte order and header bounds.
    offset = struct.unpack_from('<Q', blob, 32)[0]
    size, count = struct.unpack_from('<HH', blob, 54)
    if count == 0xffff:
        raise FormatError("extended-numbered ELF program headers are unsupported")
    if count and (not offset or size < 56 or offset + count * size > len(blob)):
        raise FormatError("invalid ELF program header table")
    loads = []
    for index in range(count):
        kind, flags, file_off, address, _, file_size, mem_size, _ = struct.unpack_from(
            '<IIQQQQQQ', blob, offset + index * size)
        if kind != 1:  # PT_LOAD
            continue
        if (file_size > mem_size or address + mem_size > (1 << 64)
                or (file_size and file_off + file_size > len(blob))):
            raise FormatError(f"invalid ELF PT_LOAD #{index} bounds")
        loads.append(LoadSegment(index, flags, file_off, address,
                                 address + file_size, address + mem_size))
    return ExecutionMap(loads)


def form_value(r, form, sections):
    if form == 0x08:  # string
        return r.string()
    if form in (0x0e, 0x1f):  # strp, line_strp
        offset = r.uint(4)
        name = '.debug_str' if form == 0x0e else '.debug_line_str'
        if name not in sections or offset >= len(sections[name]):
            raise FormatError(f"invalid {name} reference {offset:#x}")
        return Reader(sections[name], offset).string()
    sizes = {0x0b: 1, 0x05: 2, 0x06: 4, 0x07: 8, 0x1e: 16}
    if form in sizes:
        return r.uint(sizes[form])
    if form in (0x0f, 0x0d):
        return r.leb(signed=form == 0x0d)
    if form == 0x09:  # block
        r.reserve(r.leb())
        return None
    raise FormatError(f"unsupported DW_FORM {form:#x} at {r.pos:#x}")


def table(r, sections):
    layout = [(r.leb(), r.leb()) for _ in range(r.uint(1))]
    count = r.leb()
    if count and (not layout or count > r.end - r.pos):
        raise FormatError("invalid line table entry count")
    entries = []
    for _ in range(count):
        fields = {kind: form_value(r, form, sections) for kind, form in layout}
        if not isinstance(fields.get(1), str):
            raise FormatError("missing text DW_LNCT_path")
        entries.append(fields)
    return entries


def paths(dirs, files):
    result = []
    for fields in files:
        name = fields[1]
        if posixpath.isabs(name):
            result.append(posixpath.normpath(name))
            continue
        idx = fields.get(2, 0)
        if not isinstance(idx, int) or idx < 0 or idx >= len(dirs):
            raise FormatError(f"invalid directory index {idx!r}")
        directory = dirs[idx][1]
        if idx and not posixpath.isabs(directory):
            directory = posixpath.join(dirs[0][1], directory)
        result.append(posixpath.normpath(posixpath.join(directory, name)))
    return result


@dataclass
class State:
    address: int = 0
    line: int = 1
    column: int = 0
    file: int = 1
    isa: int = 0
    discriminator: int = 0
    is_stmt: bool = False
    basic_block: bool = False
    prologue_end: bool = False
    epilogue_begin: bool = False


@dataclass
class Row:
    unit: int
    sequence: int
    state: State
    path: str
    end_sequence: bool

    def export(self):
        return dict(unit=self.unit, sequence=self.sequence, path=self.path,
                    end_sequence=self.end_sequence, **asdict(self.state))


def decode_unit(unit, r, sections):
    if r.uint(2) != 5:
        raise FormatError("expected DWARF version 5")
    if (r.uint(1), r.uint(1)) != (8, 0):
        raise FormatError("expected address_size=8, segment_selector_size=0")
    h = r.chunk(r.uint(4))
    minimum, max_ops, initial_stmt = h.uint(1), h.uint(1), h.uint(1)
    if not minimum or max_ops != 1 or initial_stmt > 1:
        raise FormatError("invalid instruction length, statement bit or unsupported max_ops")
    base = h.uint(1)
    if base >= 128:
        base -= 256
    spread, first = h.uint(1), h.uint(1)
    if not spread or not first:
        raise FormatError("zero line range or opcode base")
    operands = [0] + [h.uint(1) for _ in range(first-1)]
    directories = table(h, sections)
    filenames = paths(directories, table(h, sections))
    if h.pos != h.end:
        raise FormatError("prologue length disagrees with its contents")
    rows = []
    seq = 0
    state = State(is_stmt=bool(initial_stmt))
    last = None
    pending = False

    def emit(end=False):
        nonlocal last
        if not 0 <= state.address < 1 << 64 or (last is not None and state.address < last):
            raise FormatError("invalid or decreasing address within sequence")
        if state.file >= len(filenames):
            raise FormatError(f"invalid file index {state.file}")
        rows.append(Row(unit, seq, replace(state), filenames[state.file], end))
        last = state.address
        state.discriminator = 0
        state.basic_block = state.prologue_end = state.epilogue_begin = False

    while r.pos < r.end:
        pending = True
        op = r.uint(1)
        if op >= first:
            advance, delta = divmod(op - first, spread)
            state.address += minimum * advance
            state.line += base + delta
            emit()
        elif op == 0:
            ext = r.chunk(r.leb())
            code = ext.uint(1)
            if code == 1:
                emit(True)
                seq += 1
                last = None
                state = State(is_stmt=bool(initial_stmt))
                pending = False
            elif code == 2:
                state.address = ext.uint(8)
            elif code == 3:
                raise FormatError("deprecated DW_LNE_define_file is unsupported")
            elif code == 4:
                state.discriminator = ext.leb()
            else:
                ext.pos = ext.end  # extension operands have an explicit byte length
            if ext.pos != ext.end:
                raise FormatError(f"invalid length of extended opcode {code}")
        elif op == 1:
            emit()
        elif op == 2:
            state.address += minimum * r.leb()
        elif op == 3:
            state.line += r.leb(signed=True)
        elif op == 4:
            state.file = r.leb()
        elif op == 5:
            state.column = r.leb()
        elif op == 6:
            state.is_stmt = not state.is_stmt
        elif op == 7:
            state.basic_block = True
        elif op == 8:
            state.address += minimum * ((255-first) // spread)
        elif op == 9:
            state.address += r.uint(2)
        elif op == 10:
            state.prologue_end = True
        elif op == 11:
            state.epilogue_begin = True
        elif op == 12:
            state.isa = r.leb()
        else:
            for _ in range(operands[op]):
                r.leb()
    if pending:
        raise FormatError("unterminated line sequence")
    return rows


def decode(sections):
    r = Reader(sections['.debug_line'])
    rows = []
    while r.pos < r.end:
        unit = r.pos
        try:
            size = r.uint(4)
            if size >= 0xfffffff0:
                raise FormatError("DWARF64 or reserved initial length")
            rows.extend(decode_unit(unit, r.chunk(size), sections))
        except FormatError as err:
            raise FormatError(f".debug_line unit {unit:#x}: {err}") from err
    return rows


def raw_spans(rows):
    for a, b in zip(rows, rows[1:]):
        if not a.end_sequence and a.state.address < b.state.address:
            yield a.state.address, b.state.address, a


def source(row):
    return dict(file=row.path, line=row.state.line, column=row.state.column,
                unit=hex(row.unit), sequence=row.sequence)


def interval(lo, hi):
    return dict(start=hex(lo), end=hex(hi))


class Index:
    def __init__(self, rows, coverage):
        self.spans = []
        for lo, hi, row in raw_spans(rows):
            self.spans.extend((start, end, row) for start, end in coverage.intersections(lo, hi))
        self.spans.sort(key=lambda s: s[0])
        self.starts = [s[0] for s in self.spans]
        self.max_end = []
        end = 0
        for _, hi, _ in self.spans:
            end = max(end, hi)
            self.max_end.append(end)

    def find(self, addr):
        i = bisect_right(self.starts, addr) - 1
        hits = []
        while i >= 0 and self.max_end[i] > addr:
            lo, hi, row = self.spans[i]
            if addr < hi:
                hits.append({**interval(lo, hi), **source(row)})
            i -= 1
        return list(reversed(hits))

def excluded_parts(lo, hi, coverage):
    # Refine each uncovered fragment wherever an overlapping PT_LOAD changes bounds.
    cuts = {lo, hi}
    for p in coverage.segments:
        cuts.update(v for v in (p.start, p.memory_end) if lo < v < hi)
    boundaries = sorted(cuts)
    for start, end in zip(boundaries, boundaries[1:]):
        at_address = [p for p in coverage.segments if p.start <= start < p.memory_end]
        zero_fill = [p for p in at_address if p.flags & 1 and start >= p.file_end]
        if zero_fill:
            reason, supporting = 'executable_zero_fill', zero_fill
        elif at_address:
            reason, supporting = 'non_executable_load', at_address
        else:
            reason, supporting = 'outside_loads', []
        yield dict(**interval(start, end), reason=reason, headers=[p.index for p in supporting])


def audit(rows, coverage, index):
    """Record executable headers, every clipped span, and distinct simultaneous claims."""
    def header(p):
        return dict(header=p.index, flags=hex(p.flags), offset=hex(p.offset),
                    start=hex(p.start), file_end=hex(p.file_end), memory_end=hex(p.memory_end))

    yield dict(record='executable_loads', basis='PT_LOAD/PF_X, file-backed bytes',
               loads=[header(p) for p in coverage.loads],
               non_executable_loads=[header(p) for p in coverage.segments if not p.flags & 1])

    def supported(lo, hi):
        headers = [p.index for p in coverage.loads if max(p.start, lo) < min(p.file_end, hi)]
        return dict(**interval(lo, hi), headers=headers)

    for lo, hi, row in raw_spans(rows):
        parts = list(coverage.intersections(lo, hi))
        if parts == [(lo, hi)]:
            continue
        cursor = lo
        gaps = []
        for start, end in parts:
            if cursor < start:
                gaps.extend(excluded_parts(cursor, start, coverage))
            cursor = end
        if cursor < hi:
            gaps.extend(excluded_parts(cursor, hi, coverage))
        yield dict(record='line_span', reason='outside_file_backed_executable_load',
                   action='clipped' if parts else 'excluded', raw=interval(lo, hi),
                   source=source(row), retained=[supported(a, b) for a, b in parts],
                   excluded=gaps)

    # Process all starts and ends at one address before publishing its right-hand region.
    events = []
    for i, (lo, hi, _) in enumerate(index.spans):
        events.extend(((lo, True, i), (hi, False, i)))
    active = set()
    previous = None
    for address, starts, i in sorted(events):
        if previous is not None and previous < address and len(active) > 1:
            yield dict(record='overlap', reason='multiple_line_claims',
                       **supported(previous, address),
                       sources=[source(index.spans[j][2]) for j in sorted(active)])
        if starts:
            active.add(i)
        else:
            active.remove(i)
        previous = address
