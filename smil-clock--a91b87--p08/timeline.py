"""Exact book/media coordinates for an ordered list of explicit audio excerpts."""
from bisect import bisect_right
from dataclasses import asdict, dataclass
from fractions import Fraction
import re

SECOND = 1_000_000
UNITS = {"h": 3600 * SECOND, "min": 60 * SECOND, "s": SECOND, "ms": 1000}


def micros(value):
    """Parse a SMIL normal-play-time clock, without rounding."""
    token = value.strip().removeprefix("npt=")
    count = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(h|min|ms|s)?", token)
    if count:
        ticks = Fraction(count[1]) * UNITS[count[2] or "s"]
    else:
        clock = re.fullmatch(r"(?:([0-9]+):)?([0-5][0-9]):([0-5][0-9](?:\.[0-9]+)?)", token)
        if not clock:
            raise ValueError(f"invalid nonnegative clock: {value!r}")
        ticks = (3600 * int(clock[1] or 0) + 60 * int(clock[2]) + Fraction(clock[3])) * SECOND
    if ticks.denominator != 1:
        raise ValueError(f"clock is finer than a microsecond: {value!r}")
    return ticks.numerator


@dataclass(frozen=True)
class Excerpt:
    document: str
    anchor: str
    source: str
    begin_us: int
    end_us: int


@dataclass(frozen=True)
class Clip(Excerpt):
    occurrence: int
    book_begin_us: int
    book_end_us: int


class Timeline:
    def __init__(self, excerpts):
        self.clips = []
        self.ends = []
        self.by_source = {}
        self.duration = 0
        for occurrence, item in enumerate(excerpts, 1):
            if not 0 <= item.begin_us < item.end_us:
                raise ValueError(f"{item.document}#{item.anchor}: expected begin < end")
            start = self.duration
            self.duration += item.end_us - item.begin_us
            clip = Clip(**asdict(item), occurrence=occurrence, book_begin_us=start,
                        book_end_us=self.duration)
            self.clips.append(clip)
            self.ends.append(self.duration)
            self.by_source.setdefault(clip.source, []).append(clip)
        if not self.clips:
            raise ValueError("no audio excerpts")

    def seek(self, time):
        if not 0 <= time < self.duration:
            raise ValueError(f"book time outside [0, {self.duration}) microseconds")
        clip = self.clips[bisect_right(self.ends, time)]
        return position(clip, time - clip.book_begin_us)

    def locate(self, source, time):
        return [position(clip, time - clip.begin_us) for clip in self.by_source.get(source, ())
                if clip.begin_us <= time < clip.end_us]

    def excerpt(self, start, end):
        if not 0 <= start < end <= self.duration:
            raise ValueError(f"excerpt requires 0 <= start < end <= {self.duration} microseconds")
        parts = []
        index = bisect_right(self.ends, start)
        while index < len(self.clips):
            clip = self.clips[index]
            if clip.book_begin_us >= end:
                break
            lo, hi = max(start, clip.book_begin_us), min(end, clip.book_end_us)
            row = asdict(clip)
            row.update(book_begin_us=lo, book_end_us=hi,
                       begin_us=clip.begin_us + lo - clip.book_begin_us,
                       end_us=clip.begin_us + hi - clip.book_begin_us)
            parts.append(row)
            index += 1
        return {"time_unit": "microsecond", "duration_us": end - start, "parts": parts}

    def ledger(self):
        rows = []
        previous = {}
        for clip in self.clips:
            row = asdict(clip)
            prior = previous.get(clip.source)
            row["previous_source_occurrence"] = prior.occurrence if prior else None
            row["source_jump_us"] = clip.begin_us - prior.end_us if prior else None
            rows.append(row)
            previous[clip.source] = clip
        return {"time_unit": "microsecond", "duration_us": self.duration, "clips": rows}


def position(clip, offset):
    return {"occurrence": clip.occurrence, "document": clip.document, "anchor": clip.anchor,
            "book_us": clip.book_begin_us + offset, "source": clip.source, "source_us": clip.begin_us + offset}
