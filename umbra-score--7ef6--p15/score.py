"""The validated, versioned score language."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import TypeAlias

from polygons import contour_error


Point: TypeAlias = tuple[float, float]
Position: TypeAlias = tuple[float, float, float]
MAX_COORD = 1_000_000
DEFAULT_TOLERANCE = 0.5
MAX_SOURCE_BYTES = 2_000_000


class ScoreError(ValueError):
    """An author can repair the field described in the error."""


@dataclass(frozen=True)
class Screen:
    width: int
    height: int
    z: float
    glow: Point
    radius: float
    paper: tuple[str, str, str]


@dataclass(frozen=True)
class Key:
    t: float
    position: Position
    angle: float = 0
    scale: float = 1


@dataclass(frozen=True)
class Occluder:
    name: str
    points: tuple[Point, ...]
    keys: tuple[Key, ...]
    fill: str
    opacity: float


@dataclass(frozen=True)
class Detail:
    layer: str
    shape: str
    values: tuple
    color: str
    opacity: float
    stroke_width: float = 1


@dataclass(frozen=True)
class Score:
    title: str
    caption: str
    duration: float
    fps: int
    tolerance_px: float
    screen: Screen
    lamp: tuple[Key, ...]
    occluders: tuple[Occluder, ...]
    scenery: tuple[Detail, ...]
    frames: tuple[float, ...]


def fields(value, path, required, optional=()):
    if not isinstance(value, dict):
        raise ScoreError(f"{path}: expected an object")
    missing = set(required) - value.keys()
    if missing:
        raise ScoreError(f"{path}: missing field {min(missing)!r}")
    unexpected = value.keys() - set(required) - set(optional)
    if unexpected:
        raise ScoreError(f"{path}: unknown field {min(unexpected)!r}")
    return value


def array(value, path, least, most):
    if not isinstance(value, list) or not least <= len(value) <= most:
        size = str(least) if least == most else f"{least}–{most}"
        raise ScoreError(f"{path}: expected an array of {size} items")
    return value


def number(value, path, low=-MAX_COORD, high=MAX_COORD):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ScoreError(f"{path}: expected a finite number in [{low}, {high}]")
    return float(value)


def integer(value, path, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ScoreError(f"{path}: expected an integer in [{low}, {high}]")
    return value


def vector(value, path, size):
    return tuple(number(item, f"{path}[{index}]")
                 for index, item in enumerate(array(value, path, size, size)))


def clock(value, path, end):
    seconds = number(value, path, 0, end)
    if seconds != round(seconds, 6):
        raise ScoreError(f"{path}: use at most six decimal places for seconds")
    return seconds


def words(value, path, low, high):
    if not isinstance(value, str):
        raise ScoreError(f"{path}: expected text")
    trimmed = value.strip()
    if not low <= len(trimmed) <= high or re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]", value):
        raise ScoreError(f"{path}: expected {low}–{high} printable characters")
    return trimmed


def color(value, path):
    if not isinstance(value, str) or re.fullmatch(r"#[0-9a-fA-F]{6}", value) is None:
        raise ScoreError(f"{path}: expected a color in #RRGGBB form")
    return value.lower()


def vertices(value, path, closed):
    points = tuple(vector(point, f"{path}[{i}]", 2)
                   for i, point in enumerate(array(value, path, 3 if closed else 2, 256)))
    if closed:
        if points[-1] == points[0]:
            points = points[:-1]
        if error := contour_error(points):
            raise ScoreError(f"{path}: {error}")
    return points


def track(value, path, duration, rotating):
    keys = []
    previous = -1.0
    angle = 0.0
    for i, item in enumerate(array(value, path, 1, 128)):
        location = f"{path}[{i}]"
        key = fields(item, location, ("t", "position"), ("angle", "scale") if rotating else ())
        t = clock(key["t"], f"{location}.t", duration)
        if (i == 0 and t != 0) or not previous < t < duration:
            raise ScoreError(f"{location}.t: start at 0, increase strictly, and finish before duration")
        position = vector(key["position"], f"{location}.position", 3)
        if rotating:
            authored = number(key.get("angle", 0), f"{location}.angle", -360_000, 360_000)
            angle = nearest_angle(angle, authored) if i else authored % 360
        scale = number(key.get("scale", 1), f"{location}.scale", 0.001, 64)
        keys.append(Key(t, position, angle, scale))
        previous = t
    first = keys[0]
    keys.append(Key(duration, first.position, nearest_angle(angle, first.angle), first.scale))
    return tuple(keys)


def nearest_angle(previous, target):
    delta = (target - previous + 180) % 360 - 180
    return previous + (180 if delta == -180 and target > previous else delta)


def screen_from(value):
    data = fields(value, "screen", ("width", "height", "z"), ("glow", "radius", "paper"))
    width = integer(data["width"], "screen.width", 32, 8192)
    height = integer(data["height"], "screen.height", 32, 8192)
    paper = tuple(color(item, f"screen.paper[{i}]") for i, item in enumerate(array(
        data.get("paper", ["#f7ce8d", "#be744a", "#392733"]), "screen.paper", 3, 3)))
    return Screen(width, height, number(data["z"], "screen.z"),
                  vector(data.get("glow", [width / 2, height / 2]), "screen.glow", 2),
                  number(data.get("radius", max(width, height) * 0.64), "screen.radius", 1, MAX_COORD),
                  paper)


def occluder_from(value, path, duration):
    required = ("id", "points", "keys")
    data = fields(value, path, required, ("fill", "opacity"))
    name = data["id"]
    if not isinstance(name, str) or re.fullmatch(r"[a-z][a-z0-9-]{0,39}", name) is None:
        raise ScoreError(f"{path}.id: expected a lowercase identifier of up to 40 characters")
    return Occluder(name, vertices(data["points"], f"{path}.points", True),
                    track(data["keys"], f"{path}.keys", duration, True),
                    color(data.get("fill", "#241a24"), f"{path}.fill"),
                    number(data.get("opacity", 1), f"{path}.opacity", 0, 1))


def detail_from(data, path):
    if not isinstance(data, dict):
        raise ScoreError(f"{path}: expected a scenery object")
    allowed = ("polygon", "ellipse", "line")
    present = [shape for shape in allowed if shape in data]
    if len(present) != 1:
        raise ScoreError(f"{path}: specify exactly one of polygon, ellipse or line")
    shape = present[0]
    color_field = "stroke" if shape == "line" else "fill"
    optional = ("opacity", "width") if shape == "line" else ("opacity",)
    fields(data, path, ("layer", shape, color_field), optional)
    layer = data["layer"]
    if layer not in ("behind", "front"):
        raise ScoreError(f"{path}.layer: expected 'behind' or 'front'")
    if shape == "ellipse":
        values = vector(data[shape], f"{path}.ellipse", 4)
        if min(values[2:]) <= 0:
            raise ScoreError(f"{path}.ellipse: both radii must be positive")
    else:
        values = vertices(data[shape], f"{path}.{shape}", shape == "polygon")
    return Detail(layer, shape, values, color(data[color_field], f"{path}.{color_field}"),
                  number(data.get("opacity", 1), f"{path}.opacity", 0, 1),
                  number(data.get("width", 1), f"{path}.width", 0.01, 1024))


def parse_score(data):
    required = ("version", "title", "duration", "screen", "lamp", "occluders")
    fields(data, "score", required, ("caption", "fps", "tolerance_px", "scenery", "frames"))
    integer(data["version"], "version", 1, 1)
    duration = clock(data["duration"], "duration", 60)
    if duration < 0.1:
        raise ScoreError("duration: use at least 0.1 seconds")
    occluders = tuple(occluder_from(item, f"occluders[{i}]", duration) for i, item in
                      enumerate(array(data["occluders"], "occluders", 1, 16)))
    names = [occluder.name for occluder in occluders]
    if len(set(names)) != len(names):
        raise ScoreError("occluders: use a unique id for every polygon")
    defaults = [round(duration * i / 6, 6) for i in range(6)]
    frames = tuple(clock(t, f"frames[{i}]", duration) for i, t in
                   enumerate(array(data.get("frames", defaults), "frames", 1, 24)))
    if any(left >= right for left, right in zip(frames, frames[1:])):
        raise ScoreError("frames: timestamps must increase strictly")
    return Score(words(data["title"], "title", 1, 80),
                 words(data.get("caption", ""), "caption", 0, 240),
                 duration, integer(data.get("fps", 24), "fps", 4, 60),
                 number(data.get("tolerance_px", DEFAULT_TOLERANCE), "tolerance_px", 0.01, 8),
                 screen_from(data["screen"]), track(data["lamp"], "lamp", duration, False),
                 occluders, tuple(detail_from(item, f"scenery[{i}]") for i, item in
                                  enumerate(array(data.get("scenery", []), "scenery", 0, 512))),
                 frames)


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ScoreError(f"duplicate JSON field {name!r}")
        result[name] = value
    return result


def load_score(path: Path):
    with path.open("rb") as handle:
        contents = handle.read(MAX_SOURCE_BYTES + 1)
    if len(contents) > MAX_SOURCE_BYTES:
        raise ScoreError(f"source exceeds {MAX_SOURCE_BYTES:,} bytes")
    try:
        data = json.loads(contents.decode("utf-8"), object_pairs_hook=unique_fields)
    except ScoreError:
        raise
    except (ValueError, RecursionError) as error:
        raise ScoreError(f"invalid UTF-8 JSON: {error}") from error
    return parse_score(data)
