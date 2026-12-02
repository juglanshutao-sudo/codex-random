"""V0 feasibility spike: an exactly hidden bump and an exactly clipped reference."""
from fractions import Fraction as F
import json


def audit():
    center, width = F(1, 64), F(1, 128)

    def triangle(x):
        return 2 / width * max(0, 1 - 2 * abs(x - center) / width)

    def simpson(n):
        samples = [triangle(F(i, n)) for i in range(n + 1)]
        weights = [1] + [4 if i % 2 else 2 for i in range(1, n)] + [1]
        return sum(w * y for w, y in zip(weights, samples)) / (3 * n)

    five = [triangle(F(i, 4)) for i in range(5)]
    thirty_three = [triangle(F(i, 32)) for i in range(33)]
    assert not any(five) and not any(thirty_three)
    assert simpson(2) == simpson(4) == 0
    assert simpson(16) == simpson(32) == 0
    recovered = (triangle(center - width / 2) + 2 * triangle(center)
                 + triangle(center + width / 2)) * width / 4
    assert recovered == 1
    edge_mass = width / 2 * triangle(center) / 2
    assert edge_mass == F(1, 2)
    return dict(center=str(center), width=str(width), area=str(recovered),
                clipped_at_center_on_boundary=str(edge_mass), plain_calls=len(five),
                scout_calls=len(thirty_three), plain_indicator=0, scout_indicator=0)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
