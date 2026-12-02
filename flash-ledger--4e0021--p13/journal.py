"""A byte-addressed NOR model and a circular, fixed-frame journal."""
from dataclasses import dataclass
import struct
import zlib

PAYLOAD_SIZE = 18
MAX_SERIAL = (1 << 64) - 1
HEADER = struct.Struct("<4sQ")
FRAME = struct.Struct("<QH18s")
CRC = struct.Struct("<I")


@dataclass(frozen=True)
class Geometry:
    sectors: int
    slots: int
    retain: int
    unit: int

    def __post_init__(self):
        if any(type(value) is not int for value in vars(self).values()):
            raise ValueError("geometry values must be integers")
        if not 2 <= self.sectors <= 32 or not 1 <= self.slots <= 64:
            raise ValueError("sectors must be 2..32 and slots 1..64")
        if not 1 <= self.retain <= self.slots:
            raise ValueError("retain must be in 1..slots")
        if self.unit not in (1, 2, 4, 8, 16):
            raise ValueError("unit must be 1, 2, 4, 8 or 16 bytes")

    @property
    def header_size(self):
        return HEADER.size + CRC.size + self.unit

    @property
    def frame_size(self):
        return FRAME.size + CRC.size + self.unit

    @property
    def sector_size(self):
        return self.header_size + self.slots * self.frame_size

    @property
    def image_size(self):
        return self.sectors * self.sector_size


@dataclass(frozen=True)
class Operation:
    label: str
    address: int
    data: bytes


class Nor:
    def __init__(self, geometry, image=None):
        self.g = geometry
        if image is not None and len(image) != geometry.image_size:
            raise ValueError(f"image must be {geometry.image_size} bytes with this geometry")
        self.data = bytearray(b"\xff" * geometry.image_size if image is None else image)

    def apply(self, op, prefix=None):
        size = len(op.data)
        if prefix is None:
            prefix = size
        if type(prefix) is not int or not 0 <= prefix <= size:
            raise ValueError("cut prefix is outside the operation")
        address = op.address
        if address < 0 or address + size > len(self.data):
            raise ValueError("operation outside media")
        if op.label == "erase":
            if address % self.g.sector_size or op.data != b"\xff" * self.g.sector_size:
                raise ValueError("erase must cover one aligned sector")
        else:
            if address % self.g.unit or size != self.g.unit:
                raise ValueError("program requires one aligned unit")
            for old, new in zip(self.data[address:address + size], op.data):
                if old & new != new:
                    raise ValueError("NOR program attempted a 0-to-1 transition")
        self.data[address:address + prefix] = op.data[:prefix]


def pack(body):
    return body + CRC.pack(zlib.crc32(body))


def checked_body(raw, unit):
    if raw[-unit:] != bytes(unit):
        return None
    body = raw[:-(unit + CRC.size)]
    if raw[len(body):-unit] != CRC.pack(zlib.crc32(body)):
        return None
    return body


def payload_bytes(text):
    if not isinstance(text, str):
        raise ValueError("event must be a UTF-8 string")
    encoded = text.encode("utf-8")
    if len(encoded) > PAYLOAD_SIZE:
        raise ValueError(f"event exceeds {PAYLOAD_SIZE} UTF-8 bytes")
    return encoded


def frame_bytes(sequence, text):
    payload = payload_bytes(text)
    return pack(FRAME.pack(sequence, len(payload), payload.ljust(PAYLOAD_SIZE, b"\xff")))


def read_frame(raw, unit):
    body = checked_body(raw, unit)
    if body is None:
        return None
    sequence, size, padded = FRAME.unpack(body)
    if not sequence or size > PAYLOAD_SIZE or padded[size:] != b"\xff" * (PAYLOAD_SIZE - size):
        return None
    try:
        return sequence, padded[:size].decode("utf-8")
    except UnicodeDecodeError:
        return None


@dataclass(frozen=True)
class State:
    sector: int
    generation: int
    frames: tuple


def mount(media):
    g = media.g
    candidates = []
    for sector in range(g.sectors):
        start = sector * g.sector_size
        body = checked_body(media.data[start:start + g.header_size], g.unit)
        if body is not None:
            magic, generation = HEADER.unpack(body)
            if magic == b"FLH1" and generation:
                candidates.append((generation, sector))
    if not candidates:
        return State(-1, 0, ())
    generation, sector = max(candidates)
    if sum(value == generation for value, _ in candidates) != 1:
        raise ValueError("ambiguous newest sector generation")
    start = sector * g.sector_size + g.header_size
    frames = []
    for index in range(g.slots):
        address = start + index * g.frame_size
        record = read_frame(media.data[address:address + g.frame_size], g.unit)
        if record is None or (frames and record[0] != frames[-1][0] + 1):
            break
        frames.append(record)
    return State(sector, generation, tuple(frames))


def recover(media):
    return list(mount(media).frames[-media.g.retain:])


def body_ops(label, start, data, unit):
    for offset in range(0, len(data), unit):
        yield Operation(label, start + offset, data[offset:offset + unit])


def write_frame(kind, start, record, unit):
    body = frame_bytes(*record)
    yield from body_ops(kind + "-body", start, body, unit)
    yield Operation(kind + "-commit", start + len(body), bytes(unit))


def plan(media, payload, adapter="commit-last"):
    """Build one append from persistent state only. An explicit ACK follows the plan."""
    if adapter not in ("commit-last", "publish-first"):
        raise ValueError("unknown adapter")
    payload_bytes(payload)
    state = mount(media)
    g = media.g
    sequence = state.frames[-1][0] + 1 if state.frames else 1
    if sequence > MAX_SERIAL:
        raise ValueError("sequence exhausted")
    record = sequence, payload
    if state.generation and len(state.frames) < g.slots:
        address = state.sector * g.sector_size + g.header_size + len(state.frames) * g.frame_size
        if media.data[address:address + g.frame_size] == b"\xff" * g.frame_size:
            return list(write_frame("append", address, record, g.unit))

    if state.generation == MAX_SERIAL:
        raise ValueError("generation exhausted")
    target = (state.sector + 1) % g.sectors
    base = target * g.sector_size
    operations = []
    erased = b"\xff" * g.sector_size
    if media.data[base:base + g.sector_size] != erased:
        operations.append(Operation("erase", base, erased))
    header = pack(HEADER.pack(b"FLH1", state.generation + 1))
    operations.extend(body_ops("header-body", base, header, g.unit))
    publish = Operation("publish", base + len(header), bytes(g.unit))
    if adapter == "publish-first":
        operations.append(publish)
    keep = g.retain - 1
    copied = state.frames[-keep:] if keep else ()
    address = base + g.header_size
    for old_record in copied:
        operations.extend(write_frame("copy", address, old_record, g.unit))
        address += g.frame_size
    operations.extend(write_frame("append", address, record, g.unit))
    if adapter == "commit-last":
        operations.append(publish)
    return operations
