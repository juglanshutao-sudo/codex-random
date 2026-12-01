"""Parse Retrograde Room notation and put every transformed event on one clock."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import lcm
import re


class ScoreError(ValueError):
    pass


PROGRAMS = {"felt": 0, "glass": 11, "reed": 71, "pluck": 46}
CHANNELS = tuple(i for i in range(16) if i != 9)
PITCHES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def pitch_name(pitch):
    return PITCHES[pitch % 12] + str(pitch // 12 - 1)


def pitch_number(word):
    match = re.fullmatch(r"([A-G])([#b]?)(-?\d{1,2})", word)
    if not match:
        raise ValueError(f"invalid pitch {word!r}; use D4, F#3, Bb4 or R")
    name, sign, octave = match.groups()
    value = (int(octave) + 1) * 12 + PITCHES.index(name) + {"b": -1, "#": 1, "": 0}[sign]
    if not 0 <= value <= 127:
        raise ValueError(f"pitch {word!r} exceeds MIDI range")
    return value


def rational(word, allow_zero=False):
    if not re.fullmatch(r"\d+(?:/[1-9]\d*)?", word):
        raise ValueError(f"invalid fraction {word!r}")
    number = Q(word)
    if number <= 0 and not allow_zero:
        raise ValueError("duration and scale must be positive")
    return number


def integer(word, low, high, label):
    if not re.fullmatch(r"[+-]?\d+", word) or not low <= int(word) <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")
    return int(word)


@dataclass(frozen=True)
class Event:
    source: int
    pitch: int | None
    start: Q
    end: Q


@dataclass(frozen=True)
class Voice:
    name: str
    instrument: str
    velocity: int
    pan: int
    order: str
    delay: Q
    scale: Q
    transpose: int
    pivot: int | None
    line: int


@dataclass(frozen=True)
class Part:
    voice: Voice
    events: tuple
    channel: int


@dataclass(frozen=True)
class Score:
    title: str
    tempo: int
    meter: tuple
    parts: tuple
    end: Q
    ppq: int

    @property
    def micros(self):
        return round(Q(60_000_000, self.tempo))


def read_voice(words, line):
    if not words or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", words[0]):
        raise ValueError("voice needs an identifier such as Copper")
    defaults = dict(instrument="felt", velocity="86", pan="64", order="forward",
                    delay="0", scale="1", transpose="0", invert=None)
    options = {}
    for option in words[1:]:
        key, equals, value = option.partition("=")
        if not equals or key not in defaults or key in options:
            raise ValueError(f"unknown or duplicate voice option {option!r}")
        options[key] = value
    opts = defaults | options
    if opts["instrument"] not in PROGRAMS:
        raise ValueError("instrument must be " + ", ".join(PROGRAMS))
    if opts["order"] not in ("forward", "reverse"):
        raise ValueError("order must be forward or reverse")
    return Voice(words[0], opts["instrument"], integer(opts["velocity"], 1, 127, "velocity"),
                 integer(opts["pan"], 0, 127, "pan"), opts["order"],
                 rational(opts["delay"], allow_zero=True), rational(opts["scale"]),
                 integer(opts["transpose"], -127, 127, "transpose"),
                 pitch_number(opts["invert"]) if opts["invert"] is not None else None, line)


def compile_score(text):
    header, motif, voices = {}, [], []
    for line, content in enumerate(text.splitlines(), 1):
        words = content.partition("//")[0].split()
        if not words:
            continue
        key, *values = words
        try:
            if key in ("title", "tempo", "meter"):
                if key in header or not values:
                    raise ValueError(f"missing or duplicate {key}")
                value = " ".join(values)
                if key == "tempo":
                    value = integer(value, 10, 480, "quarter notes per minute")
                elif key == "meter":
                    match = re.fullmatch(r"([1-9]\d?)/(1|2|4|8|16|32)", value)
                    if not match:
                        raise ValueError("meter must be 1..99 over 1, 2, 4, 8, 16 or 32")
                    value = tuple(map(int, match.groups()))
                header[key] = value
            elif key == "motif":
                if not values:
                    raise ValueError("empty motif")
                for token in values:
                    pitch, sep, duration = token.partition(":")
                    if not sep:
                        raise ValueError(f"expected pitch:duration, found {token!r}")
                    motif.append((len(motif)+1, None if pitch == "R" else pitch_number(pitch),
                                  rational(duration)))
            elif key == "voice":
                voice = read_voice(values, line)
                if voice.name in {"start_q", "end_q", "bar", "beat", "intervals_st", "motion"}:
                    raise ValueError(f"voice name {voice.name!r} is reserved by the timeline")
                if any(v.name == voice.name for v in voices):
                    raise ValueError(f"duplicate voice {voice.name!r}")
                if len(voices) == len(CHANNELS):
                    raise ValueError("a score supports 15 melodic MIDI channels")
                voices.append(voice)
            else:
                raise ValueError(f"unknown directive {key!r}")
        except (ValueError, ZeroDivisionError) as error:
            raise ScoreError(f"line {line}: {error}") from None
    if not header.keys() >= {"title", "tempo", "meter"} or not motif or not voices:
        raise ScoreError("score needs title, tempo, meter, at least one motif event and one voice")
    parts = []
    ppq = 1
    for channel, voice in zip(CHANNELS, voices):
        events = []
        cursor = voice.delay
        for source, pitch, duration in (reversed(motif) if voice.order == "reverse" else motif):
            if pitch is not None:
                if voice.pivot is not None:
                    pitch = 2 * voice.pivot - pitch
                pitch += voice.transpose
                if not 0 <= pitch <= 127:
                    raise ScoreError(f"line {voice.line}: {voice.name} puts source {source} pitch outside 0..127")
            end = cursor + voice.scale * duration
            ppq = lcm(ppq, cursor.denominator, end.denominator)
            if ppq > 32767:
                raise ScoreError(f"line {voice.line}: exact MIDI clock exceeds 32767 PPQ at source {source}")
            events.append(Event(source, pitch, cursor, end))
            cursor = end
        parts.append(Part(voice, tuple(events), channel))
    # Use the largest multiple of the exact grid up to 480 where possible.
    ppq *= max(1, 480 // ppq)
    end = max(p.events[-1].end for p in parts)
    if end * ppq > 0x0fffffff:
        raise ScoreError("score exceeds the MIDI delta-time range for its exact clock")
    return Score(header["title"], header["tempo"], header["meter"], tuple(parts), end, ppq)
