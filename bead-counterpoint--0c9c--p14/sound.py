"""Portable SMF format 1 and signed PCM previews. Both use a quarter-note grid."""
import hashlib
import io
import math
import struct
import sys
import wave
from array import array
from phrase import pitch

TPQ = 480
GATE = 408
RATE = 32000


def vlq(n):
    parts = [n & 127]
    n >>= 7
    while n:
        parts.append(128 | (n & 127))
        n >>= 7
    return bytes(reversed(parts))


def chunk(name, content):
    return name + struct.pack(">I", len(content)) + content


def midi(score, grid, parts):
    tempo = round(60_000_000 / score["bpm"]).to_bytes(3, "big")
    tracks = [chunk(b"MTrk", b"\x00\xff\x51\x03" + tempo + b"\x00\xff\x2f\x00")]
    for part in parts:
        voice = score["voices"][part - 1]
        chan = part - 1 if part < 10 else part
        name = voice["name"].encode("utf-8")
        data = bytearray(b"\x00\xff\x03" + vlq(len(name)) + name)
        data.extend((0, 0xC0 + chan, voice["program"]))
        wait = 0
        for sym in grid[part - 1]:
            note = pitch(score, part, sym)
            data.extend(vlq(wait) + bytes([0x90 + chan, note, voice["velocity"]]))
            data.extend(vlq(GATE) + bytes([0x80 + chan, note, 0]))
            wait = TPQ - GATE
        data.extend(vlq(wait) + b"\xff\x2f\x00")
        tracks.append(chunk(b"MTrk", data))
    return chunk(b"MThd", struct.pack(">HHH", 1, len(tracks), TPQ)) + b"".join(tracks)


def tone(freq, length, timbre):
    # Band-limit the three harmonic partials that differentiate the voices.
    colors = [(1, .15, .04), (.8, .32, .12), (.7, .15, .26), (1, .03, .13)]
    harmonics = [(h, a) for h, a in enumerate(colors[timbre % 4], 1) if h * freq < RATE / 2]
    norm = sum(a for _, a in harmonics)
    return [sum(a * math.sin(2 * math.pi * h * freq * i / RATE) for h, a in harmonics)
            / norm * min(1, i / 160, (length - 1 - i) / 480) for i in range(length)]


def audio(score, sections, parts):
    """Each section is a matrix, separated by exactly one beat of silence."""
    output = io.BytesIO()
    section_hashes = []
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for section, grid in enumerate(sections):
            fingerprint = hashlib.sha256()
            if section:
                wav.writeframes(bytes(2 * round(RATE * 60 / score["bpm"])))
            for col in range(len(grid)):
                start = round(col * RATE * 60 / score["bpm"])
                stop = round((col + 1) * RATE * 60 / score["bpm"])
                gate = round((stop - start) * GATE / TPQ)
                mix = [0.] * (stop - start)
                for part in parts:
                    voice = score["voices"][part - 1]
                    note = pitch(score, part, grid[part - 1][col])
                    freq = 440 * 2 ** ((note - 69) / 12)
                    samples = tone(freq, gate, voice["program"])
                    gain = voice["velocity"] / (127 * len(parts))
                    for i, sample in enumerate(samples):
                        mix[i] += sample * gain
                pcm = array("h", (round(v * 30_000) for v in mix))
                if sys.byteorder != "little":
                    pcm.byteswap()
                frames = pcm.tobytes()
                wav.writeframes(frames)
                fingerprint.update(frames)
            section_hashes.append(fingerprint.digest())
    identical = len(section_hashes) == 2 and section_hashes[0] == section_hashes[1]
    return output.getvalue(), identical
