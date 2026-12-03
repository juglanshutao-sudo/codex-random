"""Exact grid traversal. Coordinates are (column, row), zero based."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Event:
    t: Fraction
    entered: tuple
    grazed: tuple


def crossings(start, end):
    """Group newly touched cells by parameter on the center-to-center segment."""
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    nx, ny = abs(dx), abs(dy)
    sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
    yield 0, 1, (x, y), ()
    ix = iy = 0
    while ix < nx or iy < ny:
        # Next crossings are (2*i+1)/(2*n). Never compare rounded slopes.
        cross = (2 * ix + 1) * ny - (2 * iy + 1) * nx
        grazed = ()
        if cross == 0:
            numerator, denominator = 2 * ix + 1, 2 * nx
            grazed = tuple(sorted(((x + sx, y), (x, y + sy))))
            x, y, ix, iy = x + sx, y + sy, ix + 1, iy + 1
        elif cross < 0:
            numerator, denominator = 2 * ix + 1, 2 * nx
            x, ix = x + sx, ix + 1
        else:
            numerator, denominator = 2 * iy + 1, 2 * ny
            y, iy = y + sy, iy + 1
        yield numerator, denominator, (x, y), grazed


def walk(start, end):
    for numerator, denominator, entered, grazed in crossings(start, end):
        yield Event(Fraction(numerator, denominator), entered, grazed)


def impact(event, walls, policy):
    cells = (event.entered,) + (event.grazed if policy == 'closed' else ())
    return tuple(sorted(cell for cell in cells if cell in walls))


def first_hit(events, walls, policy):
    for event in events:
        cells = impact(event, walls, policy)
        if cells:
            return event.t, cells
    return None
