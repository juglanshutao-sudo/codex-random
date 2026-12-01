"""Portable SMF writer and counterpoint ledger. All musical time stays rational."""
import csv
from fractions import Fraction as Q
from itertools import combinations
import struct

from room_score import PROGRAMS, pitch_name


def variable_length(number):
    result = [number & 127]
    number >>= 7
    while number:
        result.append((number & 127) | 128)
        number >>= 7
    return bytes(reversed(result))


def meta(kind, data):
    return bytes((255, kind)) + variable_length(len(data)) + data


def track(messages, end):
    payload, cursor = bytearray(), 0
    for tick, message in messages:
        payload.extend(variable_length(tick - cursor))
        payload.extend(message)
        cursor = tick
    payload.extend(variable_length(end - cursor) + meta(47, b""))
    return b"MTrk" + struct.pack(">I", len(payload)) + payload


def write_midi(score, path):
    clock = score.ppq
    top, bottom = score.meter
    conductor = [(0, meta(3, score.title.encode())),
                 (0, meta(81, score.micros.to_bytes(3, "big"))),
                 (0, meta(88, bytes((top, bottom.bit_length()-1, 24, 8))))]
    tracks = [track(conductor, int(score.end * clock))]
    for part in score.parts:
        voice, channel = part.voice, part.channel
        messages = [(0, meta(3, voice.name.encode())),
                    (0, bytes((192+channel, PROGRAMS[voice.instrument]))),
                    (0, bytes((176+channel, 10, voice.pan)))]
        for event in part.events:
            if event.pitch is None:
                continue
            messages.extend([(int(event.start * clock), bytes((144+channel, event.pitch, voice.velocity))),
                             (int(event.end * clock), bytes((128+channel, event.pitch, 0)))])
        tracks.append(track(messages, int(part.events[-1].end * clock)))
    path.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), clock) + b"".join(tracks))


def slices(score):
    unit = Q(4, score.meter[1])
    edges = {Q(0), score.end}
    for part in score.parts:
        for event in part.events:
            edges.update((event.start, event.end))
    tick = unit
    while tick < score.end:
        edges.add(tick)
        tick += unit
    times = sorted(edges)
    indices = [0 for _ in score.parts]
    for start, end in zip(times, times[1:]):
        current = []
        for i, part in enumerate(score.parts):
            while indices[i] < len(part.events) and part.events[indices[i]].end <= start:
                indices[i] += 1
            event = part.events[indices[i]] if indices[i] < len(part.events) else None
            current.append(event if event and event.start <= start else None)
        yield start, end, current


def motion_between(before, after):
    dx, dy = (new-old for old, new in zip(before, after))
    if dx == dy == 0:
        return None
    if dx*dy < 0:
        return "contrary"
    if dx*dy == 0:
        return "oblique"
    if dx != dy:
        return "similar"
    interval = abs(after[1] - after[0])
    if interval == 0:
        return "parallel(P1)"
    if interval % 12 == 0:
        return "parallel(P8)"
    if interval % 12 == 7:
        return "parallel(P5)"
    return "parallel"


def write_timeline(score, path):
    unit = Q(4, score.meter[1])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(["start_q", "end_q", "bar", "beat", *(p.voice.name for p in score.parts), "intervals_st", "motion"])
        previous = {}
        for start, end, events in slices(score):
            beat_position = start / unit
            bar, intra_bar = divmod(beat_position, score.meter[0])
            cells = []
            sounding = []
            for part, event in zip(score.parts, events):
                if event is None:
                    cells.append(".")
                    continue
                symbol = "R" if event.pitch is None else pitch_name(event.pitch)
                prefix = "" if event.start == start else "~"
                cells.append(f"{prefix}{symbol}@{event.source}")
                if event.pitch is not None:
                    sounding.append((part.voice.name, event.pitch))
            current = {(a, b): (x, y) for (a, x), (b, y) in combinations(sounding, 2)}
            intervals, movements = [], []
            for pair, pitches in current.items():
                label = "/".join(pair)
                intervals.append(f"{label}={pitches[1]-pitches[0]:+d}")
                if pair in previous:
                    motion = motion_between(previous[pair], pitches)
                    if motion:
                        movements.append(f"{label}={motion}")
            writer.writerow([start, end, bar + 1, intra_bar + 1, *cells,
                             " ".join(intervals), " ".join(movements)])
            previous = current
