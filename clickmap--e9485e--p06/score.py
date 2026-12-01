"""The score stores musical positions; this module maps them onto a single sample clock."""
from dataclasses import dataclass
from fractions import Fraction
import math
import re

PPQ = 480
CLOCK = PPQ * 1_000_000


def whole(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} must be an integer from {low} to {high}")


def label(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 120 or not value.isprintable():
        raise ValueError(f"{field} must be printable text (1–120 characters)")


def meter_units(meter):
    if not isinstance(meter, str) or not re.fullmatch(r"[1-9][0-9]?/(2|4|8|16|32)", meter):
        raise ValueError("meter must look like 4/4 or 7/8 (denominator 2, 4, 8, 16, 32)")
    num, den = map(int, meter.split("/"))
    whole(num, 1, 32, "meter numerator")
    return num, den


def validate(score):
    if not isinstance(score, dict) or set(score) != {"version", "title", "count_in", "sections"}:
        raise ValueError("project requires version, title, count_in and sections")
    whole(score["version"], 1, 1, "project version")
    label(score["title"], "title")
    whole(score["count_in"], 0, 8, "count_in")
    if not isinstance(score["sections"], list) or len(score["sections"]) > 256:
        raise ValueError("sections must be an array of up to 256 entries")
    for index, part in enumerate(score["sections"], 1):
        try:
            if not isinstance(part, dict) or set(part) != {"name", "bars", "bpm", "meter", "groups", "density"}:
                raise ValueError("expected name, bars, bpm, meter, groups and density")
            label(part["name"], "name")
            whole(part["bars"], 1, 2048, "bars")
            bpm = part["bpm"]
            if type(bpm) not in (float, int) or not 20 <= bpm <= 400 or not math.isfinite(bpm):
                raise ValueError("quarter-note bpm must be 20–400")
            num, den = meter_units(part["meter"])
            groups = part["groups"]
            if (not isinstance(groups, list) or any(type(n) is not int or n < 1 for n in groups)
                    or sum(groups) != num):
                raise ValueError(f"groups must be positive integers adding up to {num}")
            if part["density"] not in ("units", "groups"):
                raise ValueError("density must be units or groups")
        except ValueError as exc:
            raise ValueError(f"section {index}: {exc}") from exc
    if sum(c.seconds_numerator for c in spans(score)) > 7200 * CLOCK:
        raise ValueError("score exceeds 2 hours including count-in")


@dataclass(frozen=True)
class Span:
    part: dict
    name: str
    bar: int
    bars: int
    tick: int
    clock: int
    numerator: int
    denominator: int
    tempo_us: int
    count_in: bool

    @property
    def step(self):
        return 4 * PPQ // self.denominator

    @property
    def ticks(self):
        return self.bars * self.numerator * self.step

    @property
    def seconds_numerator(self):
        return self.ticks * self.tempo_us

    def clicks(self):
        groups = self.part["groups"]
        boundaries, cursor = set(), 0
        for size in groups:
            boundaries.add(cursor)
            cursor += size
        for measure in range(self.bars):
            for unit in range(self.numerator):
                if self.count_in or self.part["density"] == "units" or unit in boundaries:
                    offset = (measure * self.numerator + unit) * self.step
                    accent = 0 if unit == 0 else 1 if unit in boundaries else 2
                    yield self.tick + offset, self.clock + offset * self.tempo_us, accent


def spans(score):
    parts = score["sections"]
    if not parts:
        return
    count = score["count_in"]
    sequence = [(p, p["bars"], False) for p in parts]
    if count:
        sequence.insert(0, (parts[0], count, True))
    tick, clock, bar = 0, 0, 1 - count
    for part, bars, count_in in sequence:
        num, den = meter_units(part["meter"])
        tempo = round(Fraction(60_000_000) / Fraction(str(part["bpm"])))
        span = Span(part, "Count-in" if count_in else part["name"], bar, bars, tick, clock, num, den, tempo, count_in)
        yield span
        tick += span.ticks
        clock += span.seconds_numerator
        bar += bars
