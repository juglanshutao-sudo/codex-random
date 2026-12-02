"""A planar umbrella cutaway and a frame-exact kinetic score."""
from dataclasses import dataclass
from math import acos, cos, hypot, isfinite, radians, sin, sqrt
from unicodedata import category, normalize


def number(value, low, high, label):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"{label} must be a finite number from {low} to {high}")
    return value


def fields(obj, allowed, label):
    if not isinstance(obj, dict) or set(obj) - set(allowed):
        raise ValueError(f"{label} expects keys from {', '.join(allowed)}")
    return obj


def wording(value, limit, label):
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text")
    value = normalize("NFC", value.strip())
    if not 1 <= len(value) <= limit or any(not c.isprintable() or category(c).startswith("M") for c in value):
        raise ValueError(f"{label} requires 1–{limit} printable, precomposed characters")
    return value


@dataclass(frozen=True)
class Rig:
    inner: float = 1.0
    stretcher: float = 1.12
    outer: float = 1.12
    gear: float = .69

    @classmethod
    def parse(cls, obj):
        fields(obj, ("stretcher", "outer", "gear"), "rig (inner length is one unit)")
        return cls(stretcher=number(obj.get("stretcher", 1.12), 1.02, 1.5, "rig.stretcher"),
                   outer=number(obj.get("outer", 1.12), .6, 1.5, "rig.outer"),
                   gear=number(obj.get("gear", .69), .45, .9, "rig.gear"))

    def pose(self, aperture):
        number(aperture, 0, 1, "aperture")
        a, b, c = self.inner, self.stretcher, self.outer
        def distance(angle):
            theta = radians(angle)
            return a * cos(theta) + sqrt(b*b - (a*sin(theta))**2)
        shut, wide = distance(4), distance(75)
        d = shut + aperture * (wide-shut)
        y = (a*a - b*b + d*d) / (2*d)
        x = sqrt(max(0., a*a - y*y))
        theta = acos(min(1., max(-1., y/a)))
        phi = self.gear * theta
        return Pose(d, (x, y), (x+c*sin(phi), y+c*cos(phi)))

    def spread(self, pose):
        left = self.pose(0).tip[0]
        right = self.pose(1).tip[0]
        return max(0., min(1., (pose.tip[0] - left)/(right-left)))


@dataclass(frozen=True)
class Pose:
    runner: float
    elbow: tuple
    tip: tuple

    def lengths(self):
        x, y = self.elbow
        tx, ty = self.tip
        one_side = (hypot(x, y), hypot(x, y-self.runner), hypot(tx-x, ty-y))
        return one_side * 2


@dataclass(frozen=True)
class Cue:
    text: str
    beats: tuple
    peak: float
    reveal: str


@dataclass(frozen=True)
class Score:
    title: str
    bpm: float
    fps: int
    rig: Rig
    cues: tuple
    palette: str

    @classmethod
    def parse(cls, obj):
        fields(obj, ("title", "bpm", "fps", "rig", "cues", "palette"), "score")
        title = wording(obj.get("title"), 30, "title")
        bpm = number(obj.get("bpm", 84), 30, 240, "bpm")
        fps = obj.get("fps", 16)
        if type(fps) is not int or not 6 <= fps <= 30:
            raise ValueError("fps must be an integer from 6 to 30")
        palette = obj.get("palette", "poppy")
        if palette not in ("poppy", "night"):
            raise ValueError("palette must be poppy or night")
        rig = Rig.parse(obj.get("rig", {}))
        arr = obj.get("cues")
        if not isinstance(arr, list) or not 1 <= len(arr) <= 12:
            raise ValueError("use 1–12 cues")
        cues = []
        for index, item in enumerate(arr, 1):
            fields(item, ("text", "beats", "peak", "reveal"), f"cue {index}")
            word = wording(item.get("text"), 24, f"cue {index} text")
            beats = item.get("beats", [1, 1, 1])
            if not isinstance(beats, list) or len(beats) != 3:
                raise ValueError(f"cue {index} beats requires [open, hold, close]")
            beats = tuple(number(v, .1, 16, "beats") for v in beats)
            peak = number(item.get("peak", 1), .35, 1, "peak")
            reveal = item.get("reveal", "center")
            if reveal not in ("center", "left", "right"):
                raise ValueError("reveal must be center, left or right")
            cues.append(Cue(word, beats, peak, reveal))
        result = cls(title, bpm, fps, rig, tuple(cues), palette)
        result.timeline()
        return result

    def timeline(self):
        frames = []
        beats_elapsed = 0.
        for index, cue in enumerate(self.cues):
            for phase, beats in zip(("opening", "hold", "closing"), cue.beats):
                beats_elapsed += beats
                end = int(beats_elapsed*60*self.fps/self.bpm+.5)
                count = end-len(frames)
                if count < (1 if phase == "hold" else 2):
                    raise ValueError(f"cue {index+1} {phase} is too short at this tempo and frame rate")
                if end > 480:
                    raise ValueError("score exceeds 480 frames; shorten beats or lower fps")
                for j in range(count):
                    # Reserve the exact fully open endpoint for the hold.
                    raw = j/count if phase == "opening" else 1-(j+1)/count
                    u = 1. if phase == "hold" else raw*raw*(3-2*raw)
                    frames.append(Frame(len(frames), index, phase, u*cue.peak))
        return frames


@dataclass(frozen=True)
class Frame:
    index: int
    cue: int
    phase: str
    aperture: float


def reveal_amount(position, spread, peak_spread, order):
    if order == "center":
        rank = abs(2*position-1)
    else:
        rank = position if order == "left" else 1-position
    return max(0., min(1., (spread/peak_spread - .14 - .48*rank)/.32))
