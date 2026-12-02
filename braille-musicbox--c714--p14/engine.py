"""Search the finite set of four-part chordal realizations."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, product
import re

NATURAL = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
SHARP_NAMES = "C C# D D# E F F# G G# A A# B".split()
RANGES = ((40, 60), (48, 67), (55, 74), (60, 81))
VOICES = ("Bass", "Tenor", "Alto", "Soprano")
PAIRS = tuple(combinations(range(4), 2))
QUALITIES = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6),
             "aug": (0, 4, 8), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10),
             "maj7": (0, 4, 7, 11), "m7b5": (0, 3, 6, 10)}
PITCH = r"[A-G][#b]?"


def pitch_class(name):
    return (NATURAL[name[0]] + {"": 0, "#": 1, "b": -1}[name[1:]]) % 12


def note_number(name):
    match = re.fullmatch(f"({PITCH})([0-8])", name)
    if not match:
        raise ValueError(f"invalid pitch {name!r}; use a note and octave, e.g. Eb4")
    letter, accidental = match[1][0], match[1][1:]
    return (int(match[2]) + 1) * 12 + NATURAL[letter] + {"": 0, "#": 1, "b": -1}[accidental]


def name_for(note):
    return f"{SHARP_NAMES[note % 12]}{note // 12 - 1}"


@dataclass(frozen=True)
class Event:
    chord: str
    tones: tuple
    bass: int
    soprano: int
    ticks: int


def parse_score(source):
    events, tempo = [], 88
    for line_number, line in enumerate(source.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            fields = line.split()
            if fields[0] == "tempo":
                if len(fields) != 2 or events or not fields[1].isdecimal() or not 20 <= int(fields[1]) <= 300:
                    raise ValueError("tempo must precede events and be an integer from 20 to 300")
                tempo = int(fields[1])
                continue
            if len(fields) != 3:
                raise ValueError("expected CHORD SOPRANO QUARTER_BEATS")
            symbol, melody, duration = fields
            match = re.fullmatch(f"({PITCH})(maj7|m7b5|m7|dim|aug|7|m)?(?:/({PITCH}))?", symbol)
            if not match:
                raise ValueError(f"unsupported chord {symbol!r}")
            root = pitch_class(match[1])
            tones = tuple((root + offset) % 12 for offset in QUALITIES[match[2] or ""])
            bass = pitch_class(match[3]) if match[3] else root
            if bass not in tones:
                raise ValueError("slash bass must be a chord tone")
            soprano = note_number(melody)
            if not 60 <= soprano <= 81 or soprano % 12 not in tones:
                raise ValueError(f"soprano {melody} must be a chord tone in C4–A5")
            ticks = Fraction(duration) * 480
            if ticks.denominator != 1 or not 1 <= ticks <= 480 * 64:
                raise ValueError("duration must represent 1 tick to 64 quarter beats at 480 PPQN")
            if len(events) >= 256:
                raise ValueError("scores support up to 256 events")
            events.append(Event(symbol, tones, bass, soprano, int(ticks)))
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError(f"line {line_number}: {error}") from None
    if not events:
        raise ValueError("score contains no chord events")
    return tempo, events


def candidates(event):
    allowed = [[n for n in range(lo, hi + 1) if n % 12 in event.tones] for lo, hi in RANGES[:3]]
    allowed[0] = [n for n in allowed[0] if n % 12 == event.bass]
    required = set(event.tones)
    for b, t, a in product(*allowed):
        s = event.soprano
        if b < t < a < s and a - t <= 12 and s - a <= 12:
            notes = (b, t, a, s)
            if {n % 12 for n in notes} == required:
                yield notes


def static_cost(event, notes):
    if len(event.tones) == 3 and sum(n % 12 == event.tones[0] for n in notes) == 1:
        return 2
    return 0


def connection(left, right):
    """Return (rule, affected voice or pair, penalty) tuples."""
    result = []
    motion = tuple(b - a for a, b in zip(left, right))
    for i, delta in enumerate(motion):
        if delta:
            result.append(("travel", VOICES[i], abs(delta)))
        if abs(delta) > (7 if i == 0 else 4):
            result.append(("leap", VOICES[i], 6))
    for low, high in PAIRS:
        if motion[low] * motion[high] <= 0:
            continue
        before = (left[high] - left[low]) % 12
        after = (right[high] - right[low]) % 12
        if before == after and after in (0, 7):
            result.append(("parallel octave" if after == 0 else "parallel fifth",
                           f"{VOICES[low]}/{VOICES[high]}", 36))
    return result


def solve(events):
    layers = [tuple(candidates(event)) for event in events]
    for index, layer in enumerate(layers):
        if not layer:
            raise ValueError(f"event {index+1} ({events[index].chord}): no voicing meets range, spacing, bass and chord coverage")
    # suffix[i][v] includes the vertical cost of v and the optimal continuation.
    suffix = [{} for layer in layers]
    for i in reversed(range(len(layers))):
        for voicing in layers[i]:
            future = 0
            if i + 1 < len(layers):
                future = min(sum(x[2] for x in connection(voicing, dest)) + tail
                             for dest, tail in suffix[i+1].items())
            suffix[i][voicing] = static_cost(events[i], voicing) + future
    return layers, suffix


def choices(previous, suffix):
    ranked = []
    for voicing, tail in suffix.items():
        incoming = connection(previous, voicing) if previous else []
        edge = sum(item[2] for item in incoming)
        ranked.append((edge + tail, voicing, edge))
    return sorted(ranked)
