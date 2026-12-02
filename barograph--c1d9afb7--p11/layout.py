"""Horizontal rhythm engraving. One user unit in the generated SVG is one mm."""
from dataclasses import dataclass
from math import inf, sqrt


@dataclass(frozen=True)
class Profile:
    inset: float
    onsets: tuple
    gaps: tuple
    springs: tuple
    minimum: float
    ideal: float


LEFT_INSET = 5.0


def profile(lanes, duration, inset=LEFT_INSET, card_minimum=0):
    # Merge simultaneous events before computing distances for the whole stack.
    dotted = {}
    for lane in lanes:
        for tick, dot in lane:
            dotted[tick] = dotted.get(tick, False) or dot
    onsets = tuple(sorted(dotted))
    gaps, springs = [], []
    for start, stop in zip(onsets, (*onsets[1:], duration)):
        clearance = 6.4 if dotted[start] else 5.1
        preferred = max(clearance + 1.2, 11 * sqrt((stop - start) / 8))
        gaps.append(clearance)
        springs.append(preferred - clearance)
    gaps[-1] += max(0, card_minimum - inset - sum(gaps))
    minimum = inset + sum(gaps)
    return Profile(inset, onsets, tuple(gaps), tuple(springs), minimum, minimum + sum(springs))


def line_cost(ideal, width, count, last, first):
    strain = (width - ideal) / ideal
    weight = 550 if strain < 0 else 135
    if last and strain > 0:
        weight *= 0.42
    orphan = 14 if last and not first and count == 1 else 0
    return 12 + weight * strain ** 2 + orphan


def break_lines(profiles, width):
    """Shortest path over measure boundaries. Stop scanning once minima overflow."""
    n = len(profiles)
    best = [0.0] + [inf] * n
    back = [0] * (n + 1)
    for end in range(1, n + 1):
        minimum = ideal = 0.0
        for start in range(end - 1, -1, -1):
            measure = profiles[start]
            minimum += measure.minimum
            ideal += measure.ideal
            if minimum > width + 1e-8:
                break
            cost = best[start] + line_cost(ideal, width, end-start, end == n, start == 0)
            if cost < best[end]:
                best[end], back[end] = cost, start
        if best[end] == inf:
            raise ValueError(f"measure {end} needs {profiles[end-1].minimum:.1f} mm; "
                             f"only {width:.1f} mm available")
    lines = []
    while n:
        lines.append((back[n], n))
        n = back[n]
    return lines[::-1]


def widths_for_line(profiles, available, last):
    minimum = sum(p.minimum for p in profiles)
    ideal = sum(p.ideal for p in profiles)
    # A sparse final line may stop short instead of amplifying rhythmic gaps.
    used = min(available, ideal * 1.18) if last else available
    spring_scale = (used - minimum) / (ideal - minimum)
    return [p.minimum + (p.ideal-p.minimum)*spring_scale for p in profiles]


def place_measure(measure, width):
    stretch = (width - measure.minimum) / sum(measure.springs)
    xs, x = {}, measure.inset
    for tick, gap, spring in zip(measure.onsets, measure.gaps, measure.springs):
        xs[tick] = x
        x += gap + stretch*spring
    return xs
