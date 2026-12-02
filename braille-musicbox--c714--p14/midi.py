"""Standard MIDI File type 1 with a conductor and four synchronous voices."""
from struct import pack
from engine import VOICES


def vlq(value):
    output = [value & 127]
    while value > 127:
        value >>= 7
        output.append(128 | (value & 127))
    return bytes(reversed(output))


def chunk(data):
    return b"MTrk" + pack(">I", len(data)) + data


def midi_file(tempo, events, notes):
    speed = round(60_000_000 / tempo).to_bytes(3, "big")
    end = bytes((0, 255, 47, 0))
    tracks = [chunk(bytes((0, 255, 81, 3)) + speed + end)]
    for channel, label in enumerate(VOICES):
        name = label.encode("ascii")
        data = bytearray((0, 255, 3, len(name)))
        data.extend(name)
        data.extend((0, 192 | channel, 52))  # General MIDI choir aahs
        for event, chord in zip(events, notes, strict=True):
            pitch = chord[channel]
            data.extend((0, 144 | channel, pitch, 76))
            data.extend(vlq(event.ticks))
            data.extend((128 | channel, pitch, 0))
        tracks.append(chunk(data + end))
    return b"MThd" + pack(">IHHH", 6, 1, len(tracks), 480) + b"".join(tracks)
