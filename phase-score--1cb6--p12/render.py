"""Portable type-1 MIDI and block-streamed stereo PCM from Note objects."""
import csv
import math
from pathlib import Path
import struct
import wave
import numpy as np
from score import CHANNELS, PPQ, PROGRAM, timing


def vlq(value):
    out = [value & 127]
    value >>= 7
    while value:
        out.insert(0, 128 | (value & 127))
        value >>= 7
    return bytes(out)


def meta(kind, data):
    return bytes([255, kind]) + vlq(len(data)) + data


def track(events, end):
    body = bytearray()
    previous = 0
    for tick, order, msg in sorted(events, key=lambda row: row[:2]):
        body.extend(vlq(tick-previous) + msg)
        previous = tick
    body.extend(vlq(end-previous) + meta(47, b""))
    return b"MTrk" + struct.pack(">I", len(body)) + body


def write_midi(path, s, notes):
    tempo, unit = timing(s)
    end = s["length"]*unit
    conductor = [(0, 0, meta(3, s["title"].encode())),
                 (0, 1, meta(81, tempo.to_bytes(3, "big"))),
                 (0, 2, meta(88, bytes([4, 2, 24, 8])))]
    for cue in s.get("cues", []):
        conductor.append((cue["step"]*unit, 3, meta(6, cue["name"].encode())))
    tracks = [track(conductor, end)]
    for i, v in enumerate(s["voices"]):
        ch = CHANNELS[i]
        events = [(0, 0, meta(3, v["name"].encode())),
                  (0, 1, bytes([192+ch, PROGRAM[v["timbre"]]])),
                  (0, 2, bytes([176+ch, 10, v["pan"]]))]
        for note in notes:
            if note.voice == i:
                events.append((note.start, 4, bytes([144+ch, note.pitch, note.velocity])))
                events.append((note.end, 3, bytes([128+ch, note.pitch, 0])))
        tracks.append(track(events, end))
    Path(path).write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ) + b"".join(tracks))


# Tuned additive patches: harmonic ratio, relative level, partial decay per second.
PATCH = {
    "felt": [(1, .76, 3.6), (3.02, .23, 10), (4.03, .12, 14)],
    "bass": [(1, .85, 1.6), (2, .31, 4.2), (3, .13, 7)],
    "glass": [(1, .59, 1.5), (2.71, .30, 3), (4.08, .19, 4.7)],
    "reed": [(1, .77, 1), (3, .21, 1.5), (5, .12, 2.4)],
    "wood": [(1, .66, 21), (1.47, .44, 34), (2.74, .28, 48)],
}


def frame(tick, rate, tempo):
    # Nearest sample, half up. Both endpoints use the absolute MIDI clock.
    denominator = PPQ*1_000_000
    return (tick*rate*tempo + denominator//2)//denominator


def write_wav(path, s, notes, rate, bounds=None):
    tempo, unit = timing(s)
    start_step, end_step = bounds or (0, s["length"])
    first = frame(unit*start_step, rate, tempo)
    final = frame(unit*end_step, rate, tempo)
    total = final-first
    timed = [(frame(n.start, rate, tempo), frame(n.end, rate, tempo), n) for n in notes]
    timed = [row for row in timed if row[1] > first and row[0] < final]
    next_note = 0
    active = []
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, rate, total, "NONE", "PCM"))
        for left in range(first, final, 8192):
            right = min(final, left+8192)
            mix = np.zeros((right-left, 2))
            active = [row for row in active if row[1] > left]
            while next_note < len(timed) and timed[next_note][0] < right:
                active.append(timed[next_note])
                next_note += 1
            for start, end, note in active:
                lo, hi = max(start,left), min(end,right)
                if hi <= lo:
                    continue
                t = np.arange(lo-start, hi-start)/rate
                v = s["voices"][note.voice]
                f = 440.0 * 2**((note.pitch-69)/12)
                signal = np.zeros(len(t))
                for partial, level, decay in PATCH[v["timbre"]]:
                    if f*partial < rate*.47:
                        signal += level*np.sin(math.tau*partial*f*t)*np.exp(-decay*t)
                # Shape both ends inside the scheduled gate, including truncated notes.
                attack = .012 if v["timbre"] == "reed" else .002
                release = np.minimum(1, (end-1-start-t*rate)/(.012*rate)).clip(0, 1)
                envelope = np.minimum(1, t/attack) * release
                signal *= envelope * (note.velocity/127)**1.5 * .46
                angle = math.pi*.5 * v["pan"]/127
                mix[lo-left:hi-left, 0] += signal*math.cos(angle)
                mix[lo-left:hi-left, 1] += signal*math.sin(angle)
            wav.writeframesraw(np.rint(30000*np.tanh(mix)).astype("<i2").tobytes())


def write_csv(path, s, notes):
    with open(path, "w", encoding="utf-8", newline="") as out:
        rows = csv.writer(out)
        rows.writerow(("voice", "channel_1based", "start_tick", "end_tick", "pitch", "velocity"))
        for n in notes:
            rows.writerow((s["voices"][n.voice]["name"], CHANNELS[n.voice]+1, n.start, n.end, n.pitch, n.velocity))
