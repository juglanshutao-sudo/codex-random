"""Packed little-endian integer PCM. Carries frame matrices in native sample units."""
from dataclasses import dataclass
from pathlib import Path
import struct

import numpy as np


@dataclass
class Audio:
    rate: int
    width: int
    samples: np.ndarray

    @property
    def channels(self):
        return self.samples.shape[1]

    @property
    def scale(self):
        return 1 << (8 * self.width - 1)


def decode(raw):
    if raw[:4] != b'RIFF' or raw[8:12] != b'WAVE':
        raise ValueError('expected a little-endian RIFF/WAVE file')
    limit = 8 + int.from_bytes(raw[4:8], 'little')
    if limit > len(raw) or limit < 12:
        raise ValueError('invalid RIFF length')
    chunks = {}
    pos = 12
    while pos < limit:
        if pos + 8 > limit:
            raise ValueError('truncated RIFF chunk header')
        name, size = struct.unpack_from('<4sI', raw, pos)
        pos += 8
        if pos + size > limit:
            raise ValueError('truncated RIFF chunk')
        if name in (b'fmt ', b'data'):
            if name in chunks:
                raise ValueError('duplicate PCM format or data chunk')
            chunks[name] = memoryview(raw)[pos:pos + size]
        pos += size + size % 2
    fmt, data = chunks.get(b'fmt '), chunks.get(b'data')
    if fmt is None or len(fmt) < 16 or data is None:
        raise ValueError('missing WAVE format or audio data')
    tag, channels, rate, byte_rate, align, bits = struct.unpack_from('<HHIIHH', fmt)
    if tag != 1 or bits not in (8, 16, 24, 32) or not channels or not rate:
        raise ValueError('requires classic PCM, 8/16/24/32 bits with positive channel count and rate')
    width = bits // 8
    if align != channels * width or byte_rate != rate * align or not data or len(data) % align:
        raise ValueError('invalid PCM frame alignment or sample rate header')
    if width == 3:
        triples = np.frombuffer(data, np.uint8).reshape(-1, 3).astype(np.int32)
        unsigned = triples[:, 0] | triples[:, 1] << 8 | triples[:, 2] << 16
        samples = (unsigned ^ 0x800000) - 0x800000
    elif width == 1:
        samples = np.frombuffer(data, np.uint8).astype(np.int16) - 128
    else:
        samples = np.frombuffer(data, '<i' + str(width))
    return Audio(rate, width, samples.reshape(-1, channels))


def encode(audio):
    s, width = audio.samples, audio.width
    if width == 3:
        s = s.astype('<i4')
        payload = s.reshape(-1).view('u1').reshape(-1, 4)[:, :3].tobytes()
    elif width == 1:
        payload = (s.astype(np.int16) + 128).astype('u1').tobytes()
    else:
        payload = s.astype('<i' + str(width)).tobytes()
    align = audio.channels * width
    fmt = struct.pack('<HHIIHH', 1, audio.channels, audio.rate, audio.rate * align, align, 8*width)
    size = len(payload)
    padding = b'\0' * (size % 2)
    return (struct.pack('<4sI4s4sI', b'RIFF', 36+size+len(padding), b'WAVE', b'fmt ', 16)
            + fmt + struct.pack('<4sI', b'data', size) + payload + padding)
