"""Read verified Ogg v0 pages at physical file offsets."""

import struct
from dataclasses import dataclass


def table_entry(value):
    value <<= 24
    for _ in range(8):
        value = ((value << 1) ^ (0x04C11DB7 if value & 0x80000000 else 0)) & 0xFFFFFFFF
    return value


TABLE = tuple(table_entry(i) for i in range(256))


def crc(data):
    value = 0
    for byte in data:
        value = ((value << 8) & 0xFFFFFFFF) ^ TABLE[(value >> 24) ^ byte]
    return value


@dataclass(frozen=True)
class Page:
    start: int
    body: int
    end: int
    flags: int
    granule: int
    serial: int
    sequence: int
    laces: bytes
    checksum: int


def candidate(data, start):
    """Only verified pages can advance by their claimed size."""
    if data[start:start + 4] != b'OggS':
        return None, 'capture_lost'
    if start + 27 > len(data):
        return None, 'header_truncated'
    version, flags, granule, serial, seq, checksum, count = struct.unpack_from(
        '<BBqIIIB', data, start + 4)
    if version or flags & ~7:
        return None, 'unsupported_header'
    body = start + 27 + count
    if body > len(data):
        return None, 'lacing_truncated'
    laces = data[start + 27:body]
    end = body + sum(laces)
    if end > len(data):
        return None, 'body_truncated'
    raw = bytearray(data[start:end])
    raw[22:26] = bytes(4)
    if crc(raw) != checksum:
        return None, 'crc_mismatch'
    return Page(start, body, end, flags, granule, serial, seq, laces, checksum), None


def scan(data, limit):
    """Yield Page or damage records. Bound search distance and candidate count per gap."""
    pos = 0
    while pos < len(data):
        page, error = candidate(data, pos)
        if page:
            yield page
            pos = page.end
            continue
        start = pos
        cutoff = min(len(data), start + limit + 4)
        rejected = 0
        page = None
        while rejected < 256:
            next_pos = data.find(b'OggS', pos + 1, cutoff)
            if next_pos < 0:
                break
            pos = next_pos
            page, _ = candidate(data, pos)
            if page:
                break
            rejected += 1
        yield {'offset': start, 'end': page.start if page else len(data),
               'code': error, 'rejected_candidates': rejected,
               'resumed_at': page.start if page else None,
               'limit_reached': not page and (cutoff < len(data) or rejected == 256)}
        if not page:
            break
        yield page
        pos = page.end
