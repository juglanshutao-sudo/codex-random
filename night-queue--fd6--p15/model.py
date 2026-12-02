"""Manifest contract and fixed-point resource model for Night Queue."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import re


class InputError(ValueError):
    pass


def _unique(items):
    out = {}
    for key, value in items:
        if key in out:
            raise InputError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def read_json(path):
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=_unique)


def fields(obj, names, where):
    if type(obj) is not dict or set(obj) != set(names.split()):
        raise InputError(f"{where} needs exactly these fields: {names}")


def integer(n, low, high, where):
    if type(n) is not int or not low <= n <= high:
        raise InputError(f"{where} must be an integer in [{low}, {high}]")
    return n


def point(obj, where):
    fields(obj, "ra_deg dec_deg", where)
    ra, dec = obj["ra_deg"], obj["dec_deg"]
    if not (type(ra) in (float, int) and 0 <= ra < 360 and
            type(dec) in (float, int) and -90 <= dec <= 90):
        raise InputError(f"{where}: require 0 <= RA < 360 and -90 <= Dec <= 90")
    return (ra, dec)


@dataclass(frozen=True)
class Target:
    id: str
    pointing: tuple
    exposure: int
    priority: int
    windows: tuple


@dataclass(frozen=True)
class Night:
    seconds: int
    start: tuple
    rate: int
    budget: int
    targets: tuple
    digest: str


def parse(data):
    fields(data, "night_s start slew_rate_arcsec_s slew_budget_arcsec targets", "manifest")
    seconds = integer(data["night_s"], 0, 604800, "night_s")
    rate = integer(data["slew_rate_arcsec_s"], 1, 1_000_000, "slew_rate_arcsec_s")
    budget = integer(data["slew_budget_arcsec"], 0, 10_000_000, "slew_budget_arcsec")
    starting = point(data["start"], "start")
    rows = data["targets"]
    if type(rows) is not list or len(rows) > 15:
        raise InputError("targets must be an array with at most 15 entries")
    targets, seen = [], set()
    for i, row in enumerate(rows):
        where = f"targets[{i}]"
        fields(row, "id pointing exposure_s priority windows", where)
        name = row["id"]
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name):
            raise InputError(f"{where}.id: require 1–64 ASCII ID characters (see README)")
        if name in seen:
            raise InputError(f"duplicate target ID {name!r}")
        seen.add(name)
        coords = point(row["pointing"], name + ".pointing")
        length = integer(row["exposure_s"], 1, 604800, name + ".exposure_s")
        priority = integer(row["priority"], 1, 1_000_000, name + ".priority")
        windows = row["windows"]
        if type(windows) is not list or len(windows) > 256:
            raise InputError(f"{name}.windows: require an array of at most 256 pairs")
        for w in windows:
            if type(w) is not list or len(w) != 2:
                raise InputError(f"{name}.windows: expected [open, close]")
            integer(w[0], 0, seconds, name + ".window.open")
            integer(w[1], w[0], seconds, name + ".window.close")
        targets.append(Target(name, coords, length, priority, tuple(map(tuple, windows))))
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return Night(seconds, starting, rate, budget, tuple(sorted(targets, key=lambda t: t.id)),
                 sha256(raw.encode()).hexdigest())


def vector(pointing):
    ra, dec = map(math.radians, pointing)
    if abs(pointing[1]) == 90:
        return (0.0, 0.0, math.copysign(1.0, dec))
    return (math.cos(ra) * math.cos(dec), math.sin(ra) * math.cos(dec), math.sin(dec))


def charge(a, b):
    """Ceil per leg after rounding angular arcseconds to 8 decimal places."""
    x, y, z = vector(a)
    u, v, w = vector(b)
    cross = math.hypot(y*w-z*v, z*u-x*w, x*v-y*u)
    angle = math.atan2(cross, x*u+y*v+z*w)
    return math.ceil(round(math.degrees(angle) * 3600, 8))


def leg_matrix(night):
    points = [t.pointing for t in night.targets] + [night.start]
    return [[charge(a, b) for b in points] for a in points]


def duration(charge_arcsec, rate):
    return (charge_arcsec + rate - 1) // rate


def slot(target, arrival):
    """Earliest fitting start and original input window index; ties use first index."""
    return min(((max(arrival, lo), idx) for idx, (lo, hi) in enumerate(target.windows)
                if max(arrival, lo) + target.exposure <= hi), default=None)
