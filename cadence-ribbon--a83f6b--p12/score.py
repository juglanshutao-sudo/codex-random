"""Hand-scored cells and orchestration for Cadence Ribbon. MIDI 60 = C4."""
from dataclasses import dataclass
import math
import random

from clockwork import frame_at, RATE


@dataclass(frozen=True)
class Part:
    name: str
    instrument: str
    drift: float
    pan: float
    gain: float


@dataclass(frozen=True)
class Movement:
    title: str
    beats: int
    seconds: int
    tail: float
    parts: tuple


SCORE = {
    "bobbin": Movement("I · Bobbin", 64, 29, 2.0, (
        Part("maple", "bar", 0, -.54, .68),
        Part("ash", "bar", 1.58, .49, .65),
        Part("soundboard", "thumb", 0, -.03, .54))),
    "undertow": Movement("II · Undertow", 48, 34, 2.7, (
        Part("keel", "thumb", -1.31, -.52, .84),
        Part("breath", "reed", 0, -.04, .54),
        Part("wake", "wire", 2.16, .58, .56))),
    "afterlight": Movement("III · Afterlight", 48, 39, 3.7, (
        Part("glass", "bell", 0, -.48, .6),
        Part("bow", "bow", -.75, .04, .48),
        Part("star", "wire", 1.52, .55, .59))),
}

# A harmonic turn every sixteen attacks in I, every twelve in II and III.
WOOD = (
    (62, 69, 64, 65, 69, 72, 67, 64),
    (62, 69, 65, 64, 70, 74, 67, 65),
    (67, 74, 69, 70, 74, 77, 64, 69),
    (69, 76, 62, 64, 69, 73, 67, 64),
)
LOW = ((38, 45, 50, 48), (34, 41, 46, 53), (43, 50, 46, 40), (45, 52, 43, 49))
REED = ((57, 62, 64, 65), (58, 62, 65, 69), (58, 57, 55, 62), (57, 61, 62, 64))
WIRE = (
    (62, 69, 64, 65, 69, 64), (65, 70, 69, 65, 62, 64),
    (70, 69, 65, 67, 62, 64), (69, 64, 61, 64, 67, 69),
)
GLASS = (
    (62, 69, 64, 65), (65, 72, 67, 69),
    (67, 74, 69, 70), (62, 69, 64, 65),
)


def note(slug, part, k):
    """Return (MIDI pitch, duration in seconds, notated accent), or a written rest."""
    m = SCORE[slug]
    if k == m.beats:
        pitches = {"bobbin": (62, 74, 38), "undertow": (38, 57, 74), "afterlight": (62, 57, 86)}
        return pitches[slug][part], m.tail - .1, 1.15
    section = 4 * k // m.beats
    if slug == "bobbin":
        if part == 2:
            if k % 4:
                return None
            return (38, 34, 43, 45)[section] + (7 if k % 16 == 12 else 0), .8, .88
        pitch = WOOD[section][k % 8]
        # Bring a higher answer out of the middle, then close back onto the cell.
        if part == 1 and section in (1, 2) and k % 8 >= 4:
            pitch += 12
        return pitch, (.45 if part == 0 else .36), (1.03, .64, .83, .72)[k % 4]
    if slug == "undertow":
        if part == 0:
            if k % 3 == 1:
                return None
            return LOW[section][(k % 12) // 3] + (7 if k % 3 == 2 else 0), .72, (1 if k % 3 == 0 else .60)
        if part == 1:
            if k % 3:
                return None
            return REED[section][(k % 12) // 3], 1.72, .89
        if k % 6 == 4 and section != 2:
            return None
        return WIRE[section][k % 6] + 12, .70, (1.0, .62, .73)[k % 3]
    if part == 0:
        if k % 2:
            return None
        return GLASS[section][(k // 2) % 4], 2.15, (1.05 if k % 4 == 0 else .74)
    if part == 1:
        if k % 6:
            return None
        return (50, 53, 55, 50)[section] + (7 if k % 12 else 0), 2.45, .92
    # Upper register begins with islands of sound, then exposes its complete cell.
    if section == 0 and k % 4 or section == 1 and k % 2:
        return None
    return GLASS[section][k % 4] + 12, 1.30, (.92, .58, .78, .66)[k % 4]


def events(slug, seed, seconds):
    movement = SCORE[slug]
    rng = random.Random(seed)
    rows = []
    for i, part in enumerate(movement.parts):
        for beat in range(movement.beats + 1):
            voice = note(slug, i, beat)
            if voice is None:
                continue
            pitch, length, accent = voice
            frame = frame_at(beat, movement.beats, part.drift, seconds)
            u = beat / movement.beats
            phrase = .78 + .22 * math.sin(math.pi * u)**2
            rows.append(dict(frame=frame, seconds=round(frame / RATE, 7), beat=beat,
                             part=part.name, instrument=part.instrument, midi=pitch,
                             drift_beats=part.drift, duration_s=length,
                             gain=round(part.gain * accent * phrase * rng.uniform(.91, 1.05), 6),
                             pan=round(part.pan + rng.uniform(-.075, .075), 5),
                             brightness=round(rng.uniform(.76, 1.16), 5)))
    return sorted(rows, key=lambda r: r["frame"])
