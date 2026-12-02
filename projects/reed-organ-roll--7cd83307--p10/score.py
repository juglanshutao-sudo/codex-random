"""Line-oriented score language. Beat positions are absolute quarter notes."""
from dataclasses import dataclass, field
from pathlib import Path
import math
import re

RATE = 24000
RANKS = {
    "foundation": (0, 0.105, (1, .32, .18, .15, .06, .045, .03)),
    "clarion": (0, 0.15, (.74, .65, .35, .38, .18, .16, .08, .055)),
    "octave": (12, 0.080, (.69, .24, .19, .09, .04)),
}


@dataclass
class Score:
    title: str
    tempo: float
    beats: float
    initial: float
    frames: int
    wind: str = "reservoir"
    notes: list = field(default_factory=list)
    pumps: list = field(default_factory=list)
    stops: list = field(default_factory=list)
    cues: list = field(default_factory=list)

    def frame(self, beat):
        return round(beat * 60 / self.tempo * RATE)


def num(value, low, high):
    n = float(value)
    if not math.isfinite(n) or not low <= n <= high:
        raise ValueError(f"expected a finite number in [{low}, {high}], got {value}")
    return n


def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)([1-7])", name)
    if not m:
        raise ValueError(f"invalid pitch {name} (use C4, F#3 or Bb2)")
    key, accidental, octave = m.groups()
    return (int(octave) + 1) * 12 + "C D EF G A B".index(key) + {"#":1, "b":-1, "":0}[accidental]


def pitch_name(number):
    return ("C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B")[number % 12] + str(number//12-1)


def load(path):
    headers, events = {}, []
    for ln, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        words = line.split()
        if not words or words[0].startswith("//"):
            continue
        kind, *args = words
        if kind in ("title", "tempo", "length", "initial", "wind"):
            if kind in headers or not args or (kind != "title" and len(args) != 1):
                raise ValueError(f"line {ln}: invalid or duplicate {kind}")
            headers[kind] = " ".join(args)
        else:
            events.append((ln, kind, args))
    for kind in ("title", "tempo", "length", "initial"):
        if kind not in headers:
            raise ValueError(f"missing {kind}")
    tempo = num(headers["tempo"], 20, 300)
    beats = num(headers["length"], .01, 1800)
    seconds = 60 * beats / tempo
    if seconds > 360:
        raise ValueError("score exceeds 360 seconds")
    score = Score(headers["title"], tempo, beats, num(headers["initial"], 0, 1), round(seconds*RATE))
    score.wind = headers.get("wind", "reservoir")
    if score.wind not in ("reservoir", "direct"):
        raise ValueError("wind must be reservoir or direct")
    if score.wind == "direct" and score.initial != 0:
        raise ValueError("direct wind bypasses storage; set initial to 0")
    if len(events) > 4096:
        raise ValueError("score exceeds 4096 events")
    for ln, kind, args in events:
        try:
            if kind not in ("pump", "keys", "stops", "cue") or not args:
                raise ValueError("expected pump, keys, stops or cue with a beat")
            beat = num(args[0], 0, beats)
            start = score.frame(beat)
            if start >= score.frames:
                raise ValueError("event starts at or beyond end of score")
            if kind in ("pump", "keys"):
                if len(args) < 3:
                    raise ValueError(f"{kind} needs a duration and value(s)")
                duration = num(args[1], 0, beats)
                end = score.frame(beat + duration)
                if end <= start or end > score.frames:
                    raise ValueError("duration falls outside the score or is below one audio frame")
                if kind == "pump":
                    if len(args) != 3:
                        raise ValueError("use pump BEAT DURATION CHARGE")
                    score.pumps.append((start, end, num(args[2], 0, 1)))
                else:
                    pitches = [midi(name) for name in args[2:]]
                    if len(set(pitches)) != len(pitches):
                        raise ValueError("duplicate pitch in chord")
                    score.notes.extend((start, end, p) for p in pitches)
            elif kind == "stops":
                ranks = args[1:]
                if ranks == ["off"]:
                    ranks = []
                elif not ranks or len(set(ranks)) != len(ranks) or any(r not in RANKS for r in ranks):
                    raise ValueError(f"choose distinct stops from {', '.join(RANKS)}, or off")
                score.stops.append((start, tuple(ranks)))
            else:
                if len(args) != 2 or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}", args[1]):
                    raise ValueError("cue needs one name of 1–40 letters, digits, hyphens or underscores")
                score.cues.append((start, args[1]))
        except ValueError as exc:
            raise ValueError(f"line {ln}: {exc}") from exc
    for rows, label in ((score.stops, "stop changes"), (score.cues, "cues")):
        rows.sort()
        if len({row[0] for row in rows}) != len(rows):
            raise ValueError(f"simultaneous {label} are ambiguous")
    if len({c[1] for c in score.cues}) != len(score.cues):
        raise ValueError("cue names must be unique")
    if not score.stops or score.stops[0][0] != 0:
        raise ValueError("set stops at beat 0 (use off for silence)")
    score.pumps.sort()
    if any(a[1] > b[0] for a, b in zip(score.pumps, score.pumps[1:])):
        raise ValueError("overlapping pump strokes")
    held = {}
    score.notes.sort()
    for start, end, p in score.notes:
        if held.get(p, 0) > start:
            raise ValueError(f"overlapping events for one key: {pitch_name(p)}")
        held[p] = end
    return score
