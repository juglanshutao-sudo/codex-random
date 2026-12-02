"""Exact chapter-to-track coordinates. All frame intervals are half open."""
from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate

@dataclass(frozen=True)
class Track:
    frames: int
    rate: int

    @property
    def duration(self):
        return Fraction(self.frames, self.rate)


@dataclass(frozen=True, order=True)
class Position:
    track: int
    frame: int


def anchor_positions(tracks, times):
    ends = list(accumulate(track.duration for track in tracks))
    previous = None
    positions = []
    for index, t in enumerate(times):
        if index == 0 and t != 0:
            raise ValueError("the first chapter must start at zero")
        if t < 0 or t >= ends[-1] or (previous is not None and t <= previous):
            raise ValueError(f"chapter {index + 1}: starts must increase and precede book end")
        track = bisect_right(ends, t)
        origin = ends[track - 1] if track else 0
        frame = int((t - origin) * tracks[track].rate + Fraction(1, 2))
        pos = Position(track + 1, 0) if frame == tracks[track].frames else Position(track, frame)
        if (positions and pos <= positions[-1]) or pos.track == len(tracks):
            raise ValueError(f"chapter {index + 1}: zero playback length after snapping to frames")
        positions.append(pos)
        previous = t
    return positions + [Position(len(tracks), 0)]


def clips(tracks, positions):
    for chapter, (start, end) in enumerate(zip(positions, positions[1:])):
        for track in range(start.track, min(end.track + 1, len(tracks))):
            begin = start.frame if track == start.track else 0
            stop = end.frame if track == end.track else tracks[track].frames
            if stop > begin:
                yield chapter, track, begin, stop
