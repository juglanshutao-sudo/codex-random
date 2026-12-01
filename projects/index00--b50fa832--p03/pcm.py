"""Little-endian RIFF/WAVE inspection and bounded stereo PCM I/O."""
import os
import struct
import wave
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

SECTOR = 588
BLOCK = 32768


class Invalid(ValueError):
    """Input cannot be attributed without a guess."""


@dataclass(frozen=True)
class Audio:
    path: Path
    offset: int
    frames: int


def inspect(path):
    with path.open("rb") as f:
        head = f.read(12)
        if len(head) != 12 or head[:4] != b"RIFF" or head[8:] != b"WAVE":
            raise Invalid(f"{path.name}: expected little-endian RIFF/WAVE")
        end = 8 + struct.unpack_from("<I", head, 4)[0]
        if end != os.fstat(f.fileno()).st_size:
            raise Invalid(f"{path.name}: RIFF extent disagrees with file length")
        fmt = data = None
        while f.tell() < end:
            head = f.read(8)
            if len(head) != 8:
                raise Invalid(f"{path.name}: truncated chunk header")
            tag, size = struct.unpack("<4sI", head)
            pos = f.tell()
            after = pos + size + (size % 2)
            if after > end:
                raise Invalid(f"{path.name}: chunk exceeds RIFF extent")
            if tag == b"fmt ":
                if fmt or size < 16:
                    raise Invalid(f"{path.name}: invalid/duplicate fmt chunk")
                fmt = struct.unpack("<HHIIHH", f.read(16))
            if tag == b"data":
                if data or size % 4 or size == 0:
                    raise Invalid(f"{path.name}: duplicate, empty or partial PCM data")
                data = Audio(path, pos, size // 4)
            f.seek(after)
    if fmt != (1, 2, 44100, 176400, 4, 16) or data is None:
        raise Invalid(f"{path.name}: requires 44,100 Hz, stereo, signed 16-bit integer PCM")
    return data


def chunks(audio, start, frames):
    if audio is not None and (start < 0 or start + frames > audio.frames):
        raise Invalid("PCM span outside file")
    f = audio.path.open("rb") if audio else None
    try:
        if f:
            f.seek(audio.offset + 4 * start)
        while frames:
            size = min(frames, BLOCK)
            data = f.read(4 * size) if f else bytes(4 * size)
            if len(data) != 4 * size:
                raise Invalid(f"{audio.path.name}: PCM changed while reading")
            yield data
            frames -= size
    finally:
        if f:
            f.close()


@contextmanager
def writer(file):
    with wave.open(file, "wb") as out:
        out.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
        yield out
