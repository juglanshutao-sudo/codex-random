"""Read constant-tempo, format-0 Groove MIDI files. No third-party dependencies."""
import struct


def ticks(data):
    if data[:4] != b"MThd":
        raise ValueError("missing MIDI header")
    length, fmt, tracks, ppq = struct.unpack_from(">IHHH", data, 4)
    if fmt != 0 or tracks != 1 or ppq & 0x8000 or not ppq:
        raise ValueError("expected single-track metrical MIDI")
    start = length + 8
    if data[start:start+4] != b"MTrk":
        raise ValueError("missing track")
    end = start + 8 + struct.unpack_from(">I", data, start+4)[0]
    cursor = start + 8
    tick = 0
    status = None
    tempos = []
    hits = []

    def varint():
        nonlocal cursor
        value = 0
        for _ in range(4):
            byte = data[cursor]
            cursor += 1
            value = (value << 7) + (byte & 127)
            if byte < 128:
                return value
        raise ValueError("invalid VLQ")

    while cursor < end:
        tick += varint()
        event = data[cursor]
        if event & 128:
            cursor += 1
        else:
            event = status
        if event == 255:
            kind = data[cursor]
            cursor += 1
            size = varint()
            if kind == 81:
                tempos.append((tick, int.from_bytes(data[cursor:cursor+size], 'big')))
            cursor += size
            status = None
        elif event in (240, 247):
            size = varint()
            cursor += size
            status = None
        elif event is not None and 128 <= event < 240:
            status = event
            size = 1 if event >> 4 in (12, 13) else 2
            if event == 0x99 and data[cursor+1] > 0:
                hits.append((tick, data[cursor]))
            cursor += size
        else:
            raise ValueError("unsupported MIDI message")
    if tempos and (tempos[0][0] != 0 or len({x[1] for x in tempos}) != 1):
        raise ValueError("tempo map is not constant")
    return ppq, tempos[0][1] if tempos else 500000, hits
