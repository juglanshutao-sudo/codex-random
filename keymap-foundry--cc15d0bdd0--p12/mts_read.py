"""Wire-only decoder for concatenated MIDI 1.0 real-time single-note change (08 02)."""
import math


def read_stream(data):
    if not data:
        raise ValueError("empty SysEx stream")
    pos = 0
    frame = 0
    while pos < len(data):
        frame += 1
        if (len(data)-pos < 8 or data[pos:pos+2] != b"\xf0\x7f"
                or data[pos+3:pos+5] != b"\x08\x02"):
            raise ValueError(f"byte {pos}: expected an MTS real-time single-note change")
        dev, program, count = data[pos+2], data[pos+5], data[pos+6]
        end = pos+7+4*count
        if not 1 <= count <= 127 or end >= len(data) or data[end] != 247:
            raise ValueError(f"byte {pos}: invalid change count, truncated frame or missing F7")
        if any(x >= 128 for x in data[pos+1:end]):
            raise ValueError(f"byte {pos}: high bit set in SysEx data")
        for i in range(pos+7, end, 4):
            key, base, msb, lsb = data[i:i+4]
            changed = (base, msb, lsb) != (127, 127, 127)
            midi = (base + msb/128 + lsb/16384) if changed else None
            yield dict(frame=frame, device=dev, program=program, key=key,
                       status="tuned" if changed else "no_change",
                       word=data[i+1:i+4].hex(" "), decoded_midi=midi,
                       decoded_hz=440 * math.exp2((midi-69)/12) if changed else None)
        pos = end+1
