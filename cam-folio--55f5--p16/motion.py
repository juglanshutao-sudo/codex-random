"""Piecewise analytic motion laws and validation of a one-turn schedule."""
from dataclasses import dataclass
import json
import math

LAWS = ("dwell", "harmonic", "cycloidal", "345", "4567")


@dataclass(frozen=True)
class Segment:
    law: str
    start_deg: float
    span_deg: float
    initial_mm: float
    end_mm: float

    def evaluate(self, u):
        f, v, a, j = normalized(self.law, u)
        if u in (0, 1):
            v = 0.
            if self.law != "harmonic":
                a = 0.
            if self.law == "harmonic":
                j = 0.
        h = self.end_mm - self.initial_mm
        beta = math.radians(self.span_deg)
        position = self.initial_mm if u == 0 else self.end_mm if u == 1 else self.initial_mm + h * f
        return position, h * v / beta, h * a / beta**2, h * j / beta**3


def normalized(law, u):
    """Dimensionless position and its first three derivatives wrt phase u."""
    if law == "dwell":
        return 0, 0, 0, 0
    if law == "harmonic":
        z = math.pi * u
        return ((1 - math.cos(z)) / 2, math.pi * math.sin(z) / 2,
                math.pi**2 * math.cos(z) / 2, -math.pi**3 * math.sin(z) / 2)
    if law == "cycloidal":
        z = math.tau * u
        return (u - math.sin(z) / math.tau, 1 - math.cos(z),
                math.tau * math.sin(z), math.tau**2 * math.cos(z))
    if law == "345":
        return (u**3 * (10 + u * (-15 + 6*u)), 30 * u**2 * (1-u)**2,
                60 * u * (1-u) * (1-2*u), 60 * (1-6*u+6*u*u))
    if law == "4567":
        return (u**4 * (35 + u * (-84 + u * (70 - 20*u))),
                140 * u**3 * (1-u)**3, 420 * u**2 * (1-u)**2 * (1-2*u),
                840 * u * (1-u) * (1-5*u+5*u*u))
    raise ValueError(f"unknown law {law!r}")


@dataclass(frozen=True)
class Design:
    name: str
    base: float
    roller: float
    rpm: float
    limit: float
    segments: tuple


def keys(obj, allowed, where):
    if not isinstance(obj, dict) or set(obj) != set(allowed):
        raise ValueError(f"{where} requires exactly {', '.join(allowed)}")


def number(value, lo, hi, where):
    if type(value) not in (int, float) or not lo <= value <= hi:
        raise ValueError(f"{where} must be a finite number in [{lo:g}, {hi:g}]")
    return float(value)


def design(obj):
    keys(obj, ("name", "base_radius_mm", "roller_radius_mm", "rpm", "pressure_limit_deg", "segments"), "design")
    if not isinstance(obj["name"], str) or not obj["name"].strip() or len(obj["name"]) > 120:
        raise ValueError("name must be a nonempty string of at most 120 characters")
    base = number(obj["base_radius_mm"], 1e-6, 1e6, "base_radius_mm")
    roller = number(obj["roller_radius_mm"], 0, 1e6, "roller_radius_mm")
    rpm = number(obj["rpm"], 1e-6, 1e6, "rpm")
    limit = number(obj["pressure_limit_deg"], 0, 90, "pressure_limit_deg")
    segments = obj["segments"]
    if not isinstance(segments, list) or not 1 <= len(segments) <= 360:
        raise ValueError("segments must be an array of 1 to 360 entries")
    schedule = []
    start = lift = 0.
    for i, seg in enumerate(segments, 1):
        where = f"segment {i}"
        keys(seg, ("law", "span_deg", "end_mm"), where)
        law = seg["law"]
        if law not in LAWS:
            raise ValueError(f"{where}: law must be one of {', '.join(LAWS)}")
        span = number(seg["span_deg"], 1e-5, 360, f"{where} span_deg")
        end = number(seg["end_mm"], 0, 1e6, f"{where} end_mm")
        if (lift == end) != (law == "dwell"):
            raise ValueError(f"{where}: dwell requires unchanged lift and motion requires a changed lift")
        schedule.append(Segment(law, start, span, lift, end))
        start += span
        lift = end
    if abs(start - 360) > 1e-9 or lift != 0:
        raise ValueError(f"cycle must total 360 deg and return to 0 mm; got {start:g} deg and {lift:g} mm")
    return Design(obj["name"], base, roller, rpm, limit, tuple(schedule))


def read_design(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON key")
        return result
    with open(path, encoding="utf-8") as stream:
        return design(json.load(stream, object_pairs_hook=unique))
