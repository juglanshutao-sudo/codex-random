"""V0: independent analytic two-family fixture at unit axial support."""
import math

def shape(diagonal):
    corner = math.sqrt(2) * diagonal
    if corner <= 1:
        return 4, 2 * corner ** 2
    if corner >= 2:
        return 4, 4
    return 8, 4 - 2 * (2 - corner) ** 2

if __name__ == '__main__':
    for value, expected in [(0.5, 4), (1.0, 8), (1.42, 4)]:
        sides, area = shape(value)
        assert sides == expected
        print(f'diagonal={value:.2f}, sides={sides}, area={area:.10f}')
    assert math.isclose(shape(1.0)[1], 8 * (math.sqrt(2) - 1))
