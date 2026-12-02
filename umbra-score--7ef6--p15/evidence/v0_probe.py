"""Independent rational arithmetic probe for the screen intersection."""
from fractions import Fraction


def shoot(lamp, blocker, screen_z):
    if not lamp[2] < blocker[2] < screen_z:
        raise ValueError("expected lamp < blocker < screen")
    ratio = Fraction(screen_z - lamp[2], blocker[2] - lamp[2])
    if ratio > 64:
        raise ValueError(f"magnification {ratio} > 64")
    return tuple(lamp[i] + ratio * (blocker[i] - lamp[i]) for i in range(2))


for label, lamp, depth, expected in [
    ("centered", (0, 0, 0), 5, ((-2, -2), (2, 2))),
    ("displaced", (3, -2, 0), 5, ((-5, 0), (-1, 4))),
    ("nearer lamp", (3, -2, 0), 2, ((-17, 3), (-7, 13))),
]:
    actual = tuple(shoot(lamp, (*corner, depth), 10) for corner in ((-1, -1), (1, 1)))
    assert actual == expected, (label, actual, expected)
    print(f"{label}: {tuple(tuple(map(str, point)) for point in actual)}")

for depth in (0, -1, 10, 11, Fraction(1, 100)):
    try:
        shoot((0, 0, 0), (1, 1, depth), 10)
    except ValueError as error:
        print(f"depth={depth}: {error}")
    else:
        raise AssertionError(f"accepted depth {depth}")
