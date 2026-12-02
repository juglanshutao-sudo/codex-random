"""Inverse-map output columns to source time and to a line through that frame."""
from collections import defaultdict
from bisect import bisect_right
from itertools import accumulate
from fractions import Fraction
import numpy as np


def plan(score, source_width, count, durations=None):
    ends = list(accumulate(durations)) if durations is not None else None
    knots = [[Fraction(str(v)) for v in row] for row in score["knots"]]
    width = score["width"]
    scales = (count - 1, source_width - 1, source_width - 1)
    strips = np.empty((width, 3), dtype=int)
    piece = 0
    for x in range(width):
        phase = Fraction(x, width - 1)
        while phase > knots[piece+1][0]:
            piece += 1
        start, end = knots[piece:piece+2]
        weight = (phase - start[0]) / (end[0] - start[0])
        for channel, scale in enumerate(scales):
            a, b = start[channel+1], end[channel+1]
            value = (a + weight * (b - a)) * scale
            if channel == 0 and ends is not None:
                instant = (a + weight*(b-a)) * ends[-1]
                strips[x, channel] = min(bisect_right(ends, instant), count-1)
            else:
                strips[x, channel] = (value.numerator*2 + value.denominator) // (2*value.denominator)
    return strips


def expose(frames, strips, width, height, count):
    by_frame = defaultdict(list)
    for column, (frame, top, bottom) in enumerate(strips):
        by_frame[frame].append((column, top, bottom))
    image = np.empty((height, len(strips), 3), dtype=np.uint8)
    rows = np.arange(height)
    divisor = max(height - 1, 1)
    read = 0
    for index, frame in enumerate(frames):
        if frame.shape != (height, width, 3):
            raise ValueError(f"frame {index}: inconsistent dimensions or channels")
        for out, top, bottom in by_frame.get(index, ()):
            source_x = (2 * (top * (divisor - rows) + bottom * rows) + divisor) // (2 * divisor)
            image[:, out] = frame[rows, source_x]
        read += 1
    if read != count:
        raise ValueError(f"expected {count} frames, found {read}")
    return image
