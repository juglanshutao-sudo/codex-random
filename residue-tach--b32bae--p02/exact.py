"""Independent exact oracle using only first/last readings to enumerate lifts."""
import json
import math
from fractions import Fraction as F


def readings(times, phase, speed):
    return [(phase + speed * t) % 1 for t in times]


def compatible(times, angles, lo, hi):
    span = times[-1] - times[0]
    delta = angles[-1] - angles[0]
    values = []
    for winding in range(math.ceil(lo * span - delta), math.ceil(hi * span - delta)):
        speed = (delta + winding) / span
        if all((angles[0] + speed * (t - times[0]) - y) % 1 == 0
               for t, y in zip(times, angles)):
            values.append(speed)
    return values


def main():
    rows = []
    for middle, count, distance in [(4, 4, F(0)), (2, 2, F(1, 2)), (3, 1, F(1, 4))]:
        times = [0, middle, 8]
        first = readings(times, F(1, 8), F(1, 20))
        rival = readings(times, F(1, 8), F(3, 10))
        speeds = compatible(times, first, F(-1, 2), F(1, 2))
        separation = abs((rival[1] - first[1] + F(1, 2)) % 1 - F(1, 2))
        assert len(speeds) == count and separation == distance
        rows.append(dict(times=times, phase="1/8", true_speed="1/20", rival_speed="3/10",
                         readings=list(map(str, first)), rival=list(map(str, rival)),
                         equal_speeds=list(map(str, speeds)), middle_distance=str(separation)))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
