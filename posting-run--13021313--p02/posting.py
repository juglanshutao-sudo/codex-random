"""Small serialized posting indexes used by the experiment. All ranges are half open."""
from struct import Struct, pack, unpack_from

FORMATS = ("gap", "fill", "raw")
HEADER = Struct("<4sB3xII")


def varint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return out


def bitmap(local_ids, size):
    out = bytearray((size + 7) // 8)
    for value in local_ids:
        out[value >> 3] |= 1 << (value & 7)
    return out


def pack_fill(buf):
    """Choose fill packets for runs of at least two zero or all-one bytes."""
    out = bytearray()
    pos = 0
    while pos < len(buf):
        first = buf[pos]
        if first in (0, 255) and pos + 1 < len(buf) and buf[pos + 1] == first:
            end = pos + 2
            while end < min(pos + 64, len(buf)) and buf[end] == first:
                end += 1
            out.append((128 if first == 0 else 192) + end - pos - 1)
        else:
            end = pos + 1
            while end < min(pos + 128, len(buf)):
                if buf[end] in (0, 255) and end + 1 < len(buf) and buf[end] == buf[end + 1]:
                    break
                end += 1
            out.append(end - pos - 1)
            out.extend(buf[pos:end])
        pos = end
    return out


def encode(ids, universe, width, codec):
    if width < 8 or width % 8 or universe < 1 or codec not in FORMATS:
        raise ValueError("positive universe and byte-aligned page width required")
    pages = [[] for _ in range((universe + width - 1) // width)]
    prev = -1
    for value in ids:
        if not isinstance(value, int) or not prev < value < universe:
            raise ValueError("document IDs must increase and lie within the universe")
        page, local = divmod(value, width)
        pages[page].append(local)
        prev = value
    offsets = [0]
    payload = bytearray()
    for page, local_ids in enumerate(pages):
        if codec == "gap":
            prev = -1
            for value in local_ids:
                payload.extend(varint(value - prev))
                prev = value
        elif local_ids or codec == "raw":
            buf = bitmap(local_ids, min(width, universe - page * width))
            payload.extend(pack_fill(buf) if codec == "fill" else buf)
        offsets.append(len(payload))
    return HEADER.pack(b"PR01", FORMATS.index(codec), universe, width) + pack(
        f"<{len(offsets)}I", *offsets) + payload


def read_gap(data, start, end, lo, hi, base):
    pos = start
    value = -1
    result = []
    while pos < end:
        shift = 0
        while True:
            byte = data[pos]
            pos += 1
            value += (byte & 127) << shift
            if byte < 128:
                break
            shift += 7
        if value >= hi:
            break
        if value >= lo:
            result.append(base + value)
    return result, pos - start


def append_bits(result, data, offset, begin, end, lo, hi, base):
    for idx in range(begin, end):
        bits = data[offset + idx - begin]
        while bits:
            bit = bits & -bits
            value = idx * 8 + bit.bit_length() - 1
            if lo <= value < hi:
                result.append(base + value)
            bits ^= bit


def read_fill(data, pos, end, lo, hi, base):
    result = []
    coord = 0
    touched = 0
    while pos < end and coord * 8 < hi:
        token = data[pos]
        pos += 1
        touched += 1
        literal = token < 128
        length = (token + 1) if literal else ((token & 63) + 1)
        limit = coord + length
        if literal:
            left, right = max(coord, lo // 8), min(limit, (hi + 7) // 8)
            if left < right:
                append_bits(result, data, pos + left - coord, left, right, lo, hi, base)
                touched += right - left
            pos += length
        elif token >= 192:
            result.extend(range(base + max(lo, coord * 8), base + min(hi, limit * 8)))
        coord = limit
    return result, touched


class Index:
    """Read indexes produced by encode. The offset directory is resident after open."""

    def __init__(self, data):
        magic, kind, universe, width = HEADER.unpack_from(data)
        if magic != b"PR01" or kind >= len(FORMATS) or not width or not universe:
            raise ValueError("invalid index header")
        self.codec = FORMATS[kind]
        self.width, self.universe, self.data = width, universe, data
        count = (universe + width - 1) // width + 1
        self.offsets = unpack_from(f"<{count}I", data, HEADER.size)
        self.base = HEADER.size + count * 4
        self.payload_size = len(data) - self.base
        if self.offsets[0] or self.offsets[-1] != self.payload_size:
            raise ValueError("invalid directory boundary")
        if any(a > b for a, b in zip(self.offsets, self.offsets[1:])):
            raise ValueError("invalid directory order")

    def read(self, lo, hi):
        if not 0 <= lo <= hi <= self.universe:
            raise ValueError("expected 0 <= lo <= hi <= universe")
        if lo == hi:
            return [], 0
        result = []
        touched = 0
        for page in range(lo // self.width, (hi - 1) // self.width + 1):
            start, end = (self.base + self.offsets[i] for i in (page, page + 1))
            if start == end:
                continue
            base = page * self.width
            left, right = max(0, lo - base), min(self.width, hi - base)
            if self.codec == "raw":
                first, last = left // 8, (right + 7) // 8
                append_bits(result, self.data, start + first, first, last, left, right, base)
                touched += last - first
            else:
                decoder = read_fill if self.codec == "fill" else read_gap
                values, work = decoder(self.data, start, end, left, right, base)
                result.extend(values)
                touched += work
        return result, touched
