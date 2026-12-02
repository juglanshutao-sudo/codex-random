"""QOI 1.0 codec and byte-addressed decoder events. No third-party dependencies."""
from dataclasses import dataclass
import struct

HEADER = struct.Struct(">4sIIBB")
END = bytes(7) + b"\x01"
MAX_PIXELS = 16_777_216
BLACK = (0, 0, 0, 255)
CLEAR = (0, 0, 0, 0)


class FormatError(ValueError):
    """A raster or QOI format constraint was violated."""


@dataclass(frozen=True, slots=True)
class Header:
    width: int
    height: int
    channels: int
    colorspace: int

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise FormatError("width and height must be positive")
        if self.width * self.height > MAX_PIXELS:
            raise FormatError(f"image exceeds {MAX_PIXELS} pixel limit")
        if self.channels not in (3, 4):
            raise FormatError("channel count must be 3 or 4")
        if self.colorspace not in (0, 1):
            raise FormatError("colorspace must be 0 or 1")

    @property
    def pixels(self):
        return self.width * self.height

    def pack(self):
        return HEADER.pack(b"qoif", self.width, self.height, self.channels, self.colorspace)


def read_header(data):
    if len(data) < HEADER.size:
        raise FormatError(f"byte {len(data)}: incomplete 14-byte header")
    magic, *fields = HEADER.unpack_from(data)
    if magic != b"qoif":
        raise FormatError("byte 0: invalid QOI magic")
    return Header(*fields)


def slot(pixel):
    r, g, b, a = pixel
    return (3*r + 5*g + 7*b + 11*a) % 64


def delta(a, b):
    return (a - b + 128) % 256 - 128


def encode(header, raw):
    if len(raw) != header.pixels * header.channels:
        raise FormatError("raster length disagrees with header")
    prev = BLACK
    cache = [CLEAR] * 64
    buf = bytearray(header.pack())
    run = 0
    for i in range(0, len(raw), header.channels):
        pixel = tuple(raw[i:i+header.channels])
        if header.channels == 3:
            pixel += (255,)
        key = slot(pixel)
        if pixel == prev:
            run += 1
            if run == 62:
                buf.append(0xfd)
                run = 0
        else:
            if run:
                buf.append(0xc0 + run - 1)
                run = 0
            if pixel == cache[key]:
                buf.append(key)
            elif pixel[3] != prev[3]:
                buf.append(0xff)
                buf.extend(pixel)
            else:
                dr, dg, db = (delta(p, q) for p, q in zip(pixel[:3], prev[:3]))
                if all(-2 <= d <= 1 for d in (dr, dg, db)):
                    buf.append(0x40 | (dr+2) << 4 | (dg+2) << 2 | (db+2))
                elif -32 <= dg <= 31 and -8 <= dr-dg <= 7 and -8 <= db-dg <= 7:
                    buf.extend((0x80 + dg + 32, (dr-dg+8) << 4 | (db-dg+8)))
                else:
                    buf.append(0xfe)
                    buf.extend(pixel[:3])
        cache[key] = pixel
        prev = pixel
    if run:
        buf.append(0xc0 + run - 1)
    buf.extend(END)
    return bytes(buf)


@dataclass(frozen=True, slots=True)
class Event:
    byte: int
    size: int
    pixel: int
    count: int
    op: str
    before: tuple
    after: tuple
    write_slot: int
    prior_value: tuple
    prior_pixel: int | None
    read_slot: int | None
    read_pixel: int | None
    deltas: tuple

    @property
    def collision(self):
        return self.prior_pixel is not None and self.prior_value != self.after


def events(data, header):
    """Yield each chunk, then verify the terminator when iteration reaches EOF."""
    pos = HEADER.size
    pixel = 0
    prev = BLACK
    cache = [CLEAR] * 64
    history = [None] * 64
    last_index = None
    # Keep a present sentinel out of operand reads, even for short payloads.
    bound = len(data) - len(END) if data.endswith(END) else len(data)
    while pixel < header.pixels:
        start = pos
        if pos >= bound:
            raise FormatError(f"byte {pos}, pixel {pixel}: image ends before its declared pixel count")
        tag = data[pos]
        pos += 1
        prev_value = prev
        count = 1
        read_slot = read_pixel = None
        deltas = ()
        if tag in (0xfe, 0xff):
            n = 3 if tag == 0xfe else 4
            op = "RGB" if n == 3 else "RGBA"
            if pos + n > bound:
                raise FormatError(f"byte {start}: truncated {op} operands")
            prev = tuple(data[pos:pos+n])
            if n == 3:
                prev += (prev_value[3],)
            pos += n
        elif tag < 0x40:
            op = "INDEX"
            read_slot = tag
            if last_index == tag:
                raise FormatError(f"byte {start}: consecutive INDEX chunks for slot {tag}")
            prev = cache[tag]
            read_pixel = history[tag]
        elif tag < 0xc0:
            if tag < 0x80:
                op = "DIFF"
                dr, dg, db = ((tag >> shift & 3) - 2 for shift in (4, 2, 0))
            else:
                op = "LUMA"
                if pos >= bound:
                    raise FormatError(f"byte {start}: truncated LUMA operand")
                extra = data[pos]
                pos += 1
                dg = (tag & 63) - 32
                dr = dg + (extra >> 4) - 8
                db = dg + (extra & 15) - 8
            deltas = (dr, dg, db)
            prev = tuple((p+d) % 256 for p, d in zip(prev, deltas)) + (prev[3],)
        else:
            op = "RUN"
            count = (tag & 63) + 1
            if pixel + count > header.pixels:
                raise FormatError(f"byte {start}, pixel {pixel}: run exceeds declared raster")
        write_slot = slot(prev)
        yield Event(start, pos-start, pixel, count, op, prev_value, prev, write_slot,
                    cache[write_slot], history[write_slot], read_slot, read_pixel, deltas)
        cache[write_slot] = prev
        history[write_slot] = pixel + count - 1
        last_index = read_slot
        pixel += count

    if data[pos:pos+8] != END:
        if data.endswith(END) and pos < bound:
            raise FormatError(f"byte {pos}: surplus payload after declared pixel count")
        if len(data) - pos < len(END):
            raise FormatError(f"byte {pos}: truncated end marker")
        raise FormatError(f"byte {pos}: invalid end marker")
    if pos + len(END) != len(data):
        raise FormatError(f"byte {pos+len(END)}: trailing bytes after end marker")


def decode(data):
    """Return header and full RGBA raster, including alpha under an RGB hint."""
    header = read_header(data)
    raw = bytearray()
    for event in events(data, header):
        raw.extend(bytes(event.after) * event.count)
    return header, raw
