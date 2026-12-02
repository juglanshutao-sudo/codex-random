"""V0: millimetre grid, one species, ideal frame. Check each physical cut."""
from decimal import Decimal as D


def scan(right_groove):
    accepted = []
    for tick in range(780, 841):
        cut = D(tick) / 2
        for moisture in (6, 14):
            panel = cut * (1 + D('0.00245') * (moisture - 10))
            inserted = (panel - 400) / 2
            if inserted < 3 or min(11, right_groove) - inserted < 2:
                break
        else:
            accepted.append(str(cut))
    return accepted


if __name__ == "__main__":
    final = 232 * (1 + D('0.00245') * 3)
    print(f"USDA 232 mm at 8% -> 11%: {final} mm")
    print("Right groove 10 mm, accepted grid:", scan(10))
    print("Right groove 9 mm, accepted grid:", scan(9))
    print("Right groove 4 mm, accepted grid:", scan(4))
    assert abs(final - D("233.7")) < D("0.05")
    assert scan(10) and not scan(9) and not scan(4)
