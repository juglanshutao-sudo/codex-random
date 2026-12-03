"""Portable RNS1 byte rANS frame codec. Python 3.8+, standard library."""
from collections import Counter
from dataclasses import dataclass
import struct
import zlib

LOW = 1 << 23
MAX_RAW = 64 << 20
HEADER = struct.Struct("<4sBBHIII")
ENTRY = struct.Struct("<BH")
WORD = struct.Struct("<I")
MAX_FRAME = HEADER.size + 256 * ENTRY.size + 2 * MAX_RAW + 8


class FrameError(ValueError):
    """The input does not describe one complete and valid RNS1 frame."""


def quantize(data, bits):
    if not 1 <= bits <= 15:
        raise ValueError("precision must be between 1 and 15")
    counts = Counter(data)
    total = 1 << bits
    if len(counts) > total:
        raise ValueError("precision too small for the observed alphabet")
    free = total - len(counts)
    bins, remainder = {}, {}
    for symbol in sorted(counts):
        whole, remainder[symbol] = divmod(counts[symbol] * free, len(data))
        bins[symbol] = 1 + whole
    missing = total - sum(bins.values())
    for symbol in sorted(bins, key=lambda s: (-remainder[s], s))[:missing]:
        bins[symbol] += 1
    return bins


def intervals(bins):
    start, model = 0, {}
    for symbol, freq in bins.items():
        model[symbol] = start, freq
        start += freq
    return model


def pack(data, bits=12):
    if len(data) > MAX_RAW:
        raise ValueError("input exceeds the 64 MiB single-frame limit")
    bins = quantize(data, bits)
    model = intervals(bins)
    state = LOW
    expelled = bytearray()
    for symbol in reversed(data):
        start, freq = model[symbol]
        ceiling = ((LOW >> bits) * 256) * freq
        while state >= ceiling:
            expelled.append(state & 255)
            state >>= 8
        quotient, residue = divmod(state, freq)
        state = (quotient << bits) + start + residue
    table = b"".join(ENTRY.pack(symbol, freq) for symbol, freq in bins.items())
    header = HEADER.pack(b"RNS1", bits, 0, len(bins), len(data), len(expelled), state)
    body = header + table + expelled[::-1] + WORD.pack(zlib.crc32(data))
    return body + WORD.pack(zlib.crc32(body))


@dataclass
class Frame:
    bits: int
    size: int
    state: int
    model: dict
    side: memoryview
    raw_crc: int


def parse(data):
    if len(data) < HEADER.size + 8:
        raise FrameError("truncated fixed header or checksums")
    magic, bits, flags, count, size, side_len, state = HEADER.unpack_from(data)
    if magic != b"RNS1":
        raise FrameError("unknown magic or version")
    if flags or not 1 <= bits <= 15:
        raise FrameError("unsupported flags or precision")
    if size > MAX_RAW:
        raise FrameError("declared output exceeds the 64 MiB limit")
    if count > min(256, 1 << bits) or bool(size) != bool(count):
        raise FrameError("invalid model cardinality for this frame")
    if not LOW <= state < LOW * 256:
        raise FrameError("initial decoder state outside normalized interval")
    offset = HEADER.size + count * ENTRY.size
    end = offset + side_len
    if side_len > 2 * size or end + 8 != len(data):
        raise FrameError("declared lengths disagree with frame extent")
    view = memoryview(data)
    if zlib.crc32(view[:-4]) != WORD.unpack_from(data, end + 4)[0]:
        raise FrameError("frame CRC32 mismatch")
    bins = {}
    previous = -1
    for symbol, freq in ENTRY.iter_unpack(view[HEADER.size:offset]):
        if symbol <= previous or not freq:
            raise FrameError("model symbols must ascend and frequencies must be positive")
        bins[symbol], previous = freq, symbol
    if bins and sum(bins.values()) != 1 << bits:
        raise FrameError("model frequency total differs from declared precision")
    return Frame(bits, size, state, intervals(bins), view[offset:end],
                 WORD.unpack_from(data, end)[0])


def decode(frame, observe=None, start=0, steps=16):
    """Decode and validate. An observer receives at most 'steps' transitions."""
    slots = b"".join(bytes([s]) * freq for s, (_, freq) in frame.model.items())
    state = frame.state
    cursor = 0
    result = bytearray()
    mask = (1 << frame.bits) - 1
    for index in range(frame.size):
        slot = state & mask
        symbol = slots[slot]
        base, freq = frame.model[symbol]
        reduced = freq * (state >> frame.bits) + slot - base
        before, old_cursor, state = state, cursor, reduced
        while state < LOW:
            if cursor == len(frame.side):
                raise FrameError("side stream exhausted before normalization")
            state = state * 256 + frame.side[cursor]
            cursor += 1
        result.append(symbol)
        if observe is not None and start <= index < start + steps:
            observe(dict(index=index, symbol=symbol, state=before, slot=slot,
                         base=base, freq=freq, inverse=reduced, side_offset=old_cursor,
                         refill=frame.side[old_cursor:cursor].hex(), next=state))
    if cursor != len(frame.side):
        raise FrameError("unused side bytes at end of stream")
    if state != LOW:
        raise FrameError("terminal state does not match encoder seed")
    if zlib.crc32(result) != frame.raw_crc:
        raise FrameError("decoded content CRC32 mismatch")
    return bytes(result)


def unpack(data):
    return decode(parse(data))
