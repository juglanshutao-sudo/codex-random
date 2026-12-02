"""Small independent SMF reader for the project's format-0 output, including bounds checks."""
import io
import struct
import sys
from pathlib import Path


def read_midi(path):
    data = io.BytesIO(Path(path).read_bytes())
    assert data.read(4) == b"MThd"
    size, fmt, count, ppq = struct.unpack(">IHHH", data.read(10))
    assert (size, fmt, count) == (6, 0, 1)
    assert data.read(4) == b"MTrk"
    length, = struct.unpack(">I", data.read(4))
    track = data.read()
    assert len(track) == length
    buf = io.BytesIO(track)

    def byte():
        value = buf.read(1)
        assert len(value) == 1, "unexpected EOF"
        return value[0]

    def vlq():
        result = 0
        for _ in range(4):
            digit = byte()
            result = result * 128 + (digit & 127)
            if digit < 128:
                return result
        raise AssertionError("invalid variable-length quantity")

    tick = 0
    events = []
    while buf.tell() < length:
        tick += vlq()
        status = byte()
        if status == 255:
            kind = byte()
            size = vlq()
            payload = buf.read(size)
            assert len(payload) == size
            if kind == 81:
                events.append((tick, "tempo", int.from_bytes(payload, "big")))
            elif kind == 47:
                assert size == 0 and buf.tell() == length
                events.append((tick, "end", 0))
        else:
            assert status in (128, 144)
            pitch, velocity = byte(), byte()
            assert pitch < 128 and velocity < 128
            events.append((tick, "on" if status == 144 and velocity else "off", pitch))
    assert events[-1][1] == "end"
    return ppq, events


if __name__ == "__main__":
    for path in sorted(Path(sys.argv[1]).glob("*.mid")):
        print(path.name, *read_midi(path), sep="\n")
