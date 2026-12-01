"""Lossless RIFF chunk handling for little-endian PCM WAVE instruments."""
from dataclasses import dataclass
import struct


PCM_SUBFORMAT = bytes.fromhex("0100000000001000800000aa00389b71")


class WaveError(ValueError):
    pass


@dataclass(frozen=True)
class Chunk:
    kind: bytes
    data: bytes
    padding: bytes = b""

    def encode(self):
        pad = self.padding or b"\0" if len(self.data) % 2 else b""
        return self.kind + struct.pack("<I", len(self.data)) + self.data + pad


def chunks(blob):
    if blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise WaveError("expected a little-endian RIFF WAVE file")
    if struct.unpack_from("<I", blob, 4)[0] + 8 != len(blob):
        raise WaveError("RIFF size disagrees with file length")
    result = []
    i = 12
    while i < len(blob):
        if i + 8 > len(blob):
            raise WaveError(f"truncated chunk header at {i}")
        size = struct.unpack_from("<I", blob, i+4)[0]
        start = i + 8
        end = start + size
        next_chunk = end + size % 2
        if next_chunk > len(blob):
            raise WaveError(f"truncated chunk at {i}")
        result.append(Chunk(blob[i:i+4], blob[start:end], blob[end:next_chunk]))
        i = next_chunk
    return result


def serialize(parts):
    body = b"WAVE" + b"".join(part.encode() for part in parts)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def unique(parts, kind, *, required=True):
    found = [part for part in parts if part.kind == kind]
    if len(found) > 1 or (required and not found):
        raise WaveError(f"expected {'exactly one' if required else 'at most one'} {kind!r} chunk")
    return found[0].data if found else None


def geometry(parts):
    fmt = unique(parts, b"fmt ")
    data = unique(parts, b"data")
    fmt_index = next(i for i, part in enumerate(parts) if part.kind == b"fmt ")
    data_index = next(i for i, part in enumerate(parts) if part.kind == b"data")
    if fmt_index > data_index:
        raise WaveError("fmt chunk must precede data")
    if len(fmt) < 16:
        raise WaveError("truncated fmt chunk")
    if len(fmt) != 16:
        if len(fmt) < 18 or struct.unpack_from("<H", fmt, 16)[0] != len(fmt) - 18:
            raise WaveError("fmt extension size disagrees with chunk length")
    code, channels, rate, byterate, align, bits = struct.unpack_from("<HHIIHH", fmt)
    if code == 0xfffe:
        if len(fmt) < 40 or fmt[24:40] != PCM_SUBFORMAT:
            raise WaveError("expected an extensible fmt with the PCM subformat")
        valid_bits, channel_mask = struct.unpack_from("<HI", fmt, 18)
        if not 1 <= valid_bits <= bits or (channel_mask and channel_mask.bit_count() != channels):
            raise WaveError("inconsistent extensible fmt precision or channel mask")
    elif code != 1:
        raise WaveError("expected integer PCM")
    if not (rate and channels) or bits not in (8,16,24,32):
        raise WaveError("expected integer PCM with 8, 16, 24 or 32 bits")
    if align != channels * (bits // 8) or byterate != rate * align or len(data) % align:
        raise WaveError("inconsistent PCM block alignment, byte rate, or partial frame")
    return rate, len(data) // align


def sampler(parts):
    data = unique(parts, b"smpl", required=False)
    if data is None:
        return None
    if len(data) < 36:
        raise WaveError("truncated smpl header")
    header = struct.unpack_from("<9I", data)
    count, extra = header[7:]
    if 36 + count * 24 + extra != len(data):
        raise WaveError("smpl loop count or sampler-specific data length mismatch")
    loops = [struct.unpack_from("<6I", data, 36 + i*24) for i in range(count)]
    return header[:7], loops, data[36 + count*24:]


def encode_sampler(header, loops, extra=b""):
    return struct.pack("<9I", *header, len(loops), len(extra)) + b"".join(
        struct.pack("<6I", *loop) for loop in loops
    ) + extra
