"""Read single-voice, whitespace-separated pitches, durations, rests and bars."""
from dataclasses import dataclass
from fractions import Fraction
import re

NOTES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
NOTE_RE = re.compile(r"([A-Ga-g])([#b♯♭]?)(-?\d{1,2})\Z")
DURATION_RE = re.compile(r"[0-9]{1,5}(?:/[0-9]{1,5})?\Z")


def parse_pitch(token):
    match = NOTE_RE.fullmatch(token)
    if not match:
        raise ValueError(f"invalid pitch {token!r} (examples: C4, F#3, Bb2)")
    name, accidental, octave = match.groups()
    alteration = int(accidental in ("#", "♯")) - int(accidental in ("b", "♭"))
    value = 12 * (int(octave) + 1) + NOTES[name.upper()] + alteration
    if not 0 <= value <= 127:
        raise ValueError(f"pitch {token!r} is outside MIDI range 0–127")
    return value


@dataclass(frozen=True)
class Event:
    label: str
    pitch: int | None
    beats: Fraction
    bar: int
    string: int | None = None


def read_score(text, transpose=0):
    events, bar, pending_bar = [], 1, False
    previous_bar = False
    for line_no, line in enumerate(text.splitlines(), 1):
        for token in line.split(";", 1)[0].replace("|", " | ").split():
            if token == "|":
                if previous_bar:
                    raise ValueError(f"line {line_no}: repeated barline; put a timed rest (e.g. R:4) in an empty measure")
                previous_bar = True
                pending_bar = bool(events)
                continue
            previous_bar = False
            if pending_bar:
                bar += 1
                pending_bar = False
            head, sep, duration = token.partition(":")
            name, at, pin = head.partition("@")
            try:
                if sep and not DURATION_RE.fullmatch(duration):
                    raise ValueError("use a positive integer or fraction for beats")
                beats = Fraction(duration) if sep else Fraction(1)
                if beats <= 0:
                    raise ValueError("beats must be positive")
                if at and (not re.fullmatch(r"[1-9][0-9]?", pin) or name.upper() == "R"):
                    raise ValueError("pin a pitched note to a string with e.g. E4@2")
                value = None if name.upper() == "R" else parse_pitch(name) + transpose
                if value is not None and not 0 <= value <= 127:
                    raise ValueError("transposed pitch outside MIDI range 0–127")
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"line {line_no}, token {token!r}: {exc}") from exc
            events.append(Event(name, value, beats, bar, int(pin) if at else None))
    if not any(event.pitch is not None for event in events):
        raise ValueError("score needs at least one pitched note")
    return events
