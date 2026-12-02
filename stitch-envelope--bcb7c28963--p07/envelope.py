"""Clip machine travel to a closed rectangle. Coordinates use integer 0.05 mm units."""
from fractions import Fraction


SIDES = ("left", "bottom", "right", "top")


def mm20(point):
    return [float(v / 20) for v in point]


def excess(point, box):
    x, y = point
    return [max(0, v) for v in (box[0]-x, box[1]-y, x-box[2], y-box[3])]


def outside_intervals(start, end, box):
    """Complement of the slab intersection in [0, 1]; boundary contacts separate events."""
    enter, leave = 0, 1
    for axis in range(2):
        a, d = start[axis], end[axis] - start[axis]
        low, high = box[axis], box[axis+2]
        if d == 0:
            if not low <= a <= high:
                return [(0, 1)]
            continue
        edges = Fraction(low-a, d), Fraction(high-a, d)
        enter = max(enter, min(edges))
        leave = min(leave, max(edges))
        if enter > leave:
            return [(0, 1)]
    intervals = []
    if enter > 0:
        intervals.append((0, enter))
    if leave < 1:
        intervals.append((leave, 1))
    return intervals


def point_at(start, end, t):
    return tuple(a + t*(b-a) for a, b in zip(start, end))


def append_excursions(events, active, record, start, end, box, departure, arrival):
    """Extend an open excursion across this record, splitting at each contact."""
    for lo, hi in outside_intervals(start, end, box):
        first, last = point_at(start, end, lo), point_at(start, end, hi)
        if active is None or lo > 0:
            active = {"first_record": record.number, "first_byte": record.offset,
                      "first_command": record.command, "first_block": record.block,
                      "from_mm": mm20(start), "to_mm": mm20(end),
                      "first_t": str(lo), "first_position_mm": mm20(first),
                      "first_outside_endpoint_mm": mm20(start if lo == 0 and any(departure) else end),
                      "max_excess_mm": 0, "sides": []}
            events.append(active)
        active.update(last_record=record.number, last_t=str(hi), last_position_mm=mm20(last))
        # A clipped endpoint inside this movement lies on the rectangle.
        first_excess = departure if lo == 0 else (0, 0, 0, 0)
        last_excess = arrival if hi == 1 else (0, 0, 0, 0)
        for side, a, b in zip(SIDES, first_excess, last_excess):
            if max(a, b) and side not in active["sides"]:
                active["sides"].append(side)
        peak = max(max(first_excess), max(last_excess)) / 20
        if peak > active["max_excess_mm"]:
            position = first if max(first_excess) >= max(last_excess) else last
            active.update(max_excess_mm=peak, peak_record=record.number, peak_position_mm=mm20(position))
        if hi < 1 or not any(arrival):
            active = None
    return active
