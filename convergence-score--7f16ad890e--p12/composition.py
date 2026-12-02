"""Validated score format and conversion from each voice's local beats to seconds."""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite
import re

from timing import Interval

PATCHES = {"mallet": 11, "pluck": 6, "reed": 71}
CHANNELS = tuple(x for x in range(16) if x != 9)
MAX_SECONDS = 120
PPQN = 960
TICKS_PER_SECOND = 1920


def fields(obj, keys, location):
    if not isinstance(obj, dict):
        raise ValueError(f"{location} must be an object")
    expected, actual = set(keys.split()), set(obj)
    if expected != actual:
        raise ValueError(f"{location}: missing {sorted(expected - actual)}, unknown {sorted(actual - expected)}")


def number(x, low, high, label, integer=False):
    if type(x) not in (int, float) or not low <= x <= high or not isfinite(x):
        raise ValueError(f"{label} must be a number in [{low}, {high}]")
    if integer and type(x) != int:
        raise ValueError(f"{label} must be an integer")
    return x


def string(x, label):
    if not isinstance(x, str) or not 1 <= len(x) <= 120 or not x.strip() or not x.isprintable():
        raise ValueError(f"{label} needs 1–120 printable characters")
    return x


def items(x, low, high, label):
    if not isinstance(x, list) or not low <= len(x) <= high:
        raise ValueError(f"{label} needs {low}–{high} entries")
    return x


@dataclass(frozen=True)
class Note:
    beat: float
    release: float
    pitch: int
    velocity: int


@dataclass(frozen=True)
class Event:
    channel: int
    note: Note
    on: float
    off: float
    bpm: float


class Voice:
    def __init__(self, data, channel, beats, seconds, theme):
        fields(data, "id instrument pan transpose entry profiles", "voice")
        self.id = string(data["id"], "voice.id")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", self.id):
            raise ValueError("voice.id needs 1–32 ASCII letters, digits, _ or -, starting with a letter")
        self.channel = channel
        instrument = string(data["instrument"], "instrument")
        if instrument not in PATCHES:
            raise ValueError("instrument must be mallet, pluck or reed")
        self.program = PATCHES[instrument]
        self.pan = number(data["pan"], 0, 127, "pan", integer=True)
        shift = number(data["transpose"], -127, 127, "transpose", integer=True)
        entry = number(data["entry"], 0, MAX_SECONDS, "entry")
        if entry >= seconds[0]:
            raise ValueError(f"{self.id}: entry must precede the first anchor")
        self.beats = beats
        self.seconds = [entry, *seconds]
        profiles = items(data["profiles"], len(seconds), len(seconds), "profiles")
        self.curves = []
        for profile in profiles:
            weights = items(profile, 2, 32, "profile weights")
            self.curves.append(Interval([number(w, 0.05, 16, "profile weight") for w in weights]))
        self.events = []
        for n in theme:
            pitch = number(n.pitch + shift, 0, 127, f"{self.id}: transposed pitch", integer=True)
            note = Note(n.beat, n.release, pitch, n.velocity)
            on, bpm = self.at(n.beat)
            off, _ = self.at(n.release)
            if round(on * TICKS_PER_SECOND) >= round(off * TICKS_PER_SECOND):
                raise ValueError(f"{self.id}: note at beat {n.beat} is shorter than MIDI resolution")
            self.events.append(Event(channel, note, on, off, bpm))

    def at(self, beat):
        k = min(bisect_right(self.beats, beat) - 1, len(self.curves) - 1)
        b0, b1 = self.beats[k:k + 2]
        s0, s1 = self.seconds[k:k + 2]
        u = self.curves[k].time((beat - b0) / (b1 - b0))
        return s0 + u * (s1 - s0), self.curves[k].bpm(u, b1 - b0, s1 - s0)


class Score:
    def __init__(self, data):
        fields(data, "format title theme_end end_second theme anchors voices", "score")
        number(data["format"], 1, 1, "format", integer=True)
        self.title = string(data["title"], "title")
        end = number(data["theme_end"], 1e-4, 10000, "theme_end")
        finish = number(data["end_second"], 0.001, MAX_SECONDS, "end_second")
        theme = []
        for i, row in enumerate(items(data["theme"], 2, 1024, "theme")):
            fields(row, "beat length pitch velocity", f"theme[{i}]")
            beat = number(row["beat"], 0, end, "theme beat")
            length = number(row["length"], 1e-6, end, "note length")
            if i == 0 and beat != 0:
                raise ValueError("theme must start at beat 0")
            if (theme and beat < theme[-1].release - 1e-10) or beat + length > end + 1e-10:
                raise ValueError(f"theme[{i}] overlaps its neighbour or extends past theme_end")
            pitch = number(row["pitch"], 0, 127, "pitch", integer=True)
            velocity = number(row["velocity"], 1, 127, "velocity", integer=True)
            theme.append(Note(beat, min(beat + length, end), pitch, velocity))
        onsets = {n.beat for n in theme}
        self.anchors = []
        beats, seconds = [0], []
        for a in items(data["anchors"], 1, 128, "anchors"):
            fields(a, "label beat second", "anchor")
            label = string(a["label"], "anchor label")
            beat = number(a["beat"], 0, end, "anchor beat")
            sec = number(a["second"], 0.001, finish, "anchor second")
            if beat not in onsets:
                raise ValueError(f"anchor {label!r} at beat {beat} has no theme attack")
            if beat <= beats[-1] or (seconds and sec <= seconds[-1]) or sec >= finish:
                raise ValueError("anchor beats and seconds must increase strictly inside the phrase")
            self.anchors.append((label, beat, sec))
            beats.append(beat)
            seconds.append(sec)
        self.end_second = finish
        self.voices = []
        ids = set()
        for ch, row in zip(CHANNELS, items(data["voices"], 2, len(CHANNELS), "voices")):
            voice = Voice(row, ch, [*beats, end], [*seconds, finish], theme)
            if voice.id in ids:
                raise ValueError(f"duplicate voice id {voice.id}")
            ids.add(voice.id)
            self.voices.append(voice)
