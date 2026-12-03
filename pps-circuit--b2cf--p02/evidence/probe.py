"""V0. Equality at a boundary must pick the unit on its right."""
from fractions import Fraction as F


def probe():
    sizes = (2, 1, 1)
    step = F(sum(sizes), 2)
    ends = [sum(sizes[:k + 1]) for k in range(len(sizes))]
    for start, expected in [(F(0), (0, 1)), (F(1), (0, 2)), (F(3, 2), (0, 2))]:
        sample = tuple(next(i for i, end in enumerate(ends) if point < end)
                       for point in (start, start + step))
        print(f"start={start} sample={sample} expected={expected}")
        assert sample == expected


if __name__ == "__main__":
    probe()
