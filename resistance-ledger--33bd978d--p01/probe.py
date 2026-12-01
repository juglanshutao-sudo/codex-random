"""V0: exact rational checks of a single interface and a missed layer."""
from fractions import Fraction as F


def main():
    a, b, left, right = F(3, 16), F(1, 16), F(1), F(100)
    series = a / left + b / right
    arithmetic = (a + b)**2 / (a * left + b * right)
    loss = a * b * (left - right)**2 / (left * right * (a * left + b * right))
    print(f"Half-cell resistances: true={series}, arithmetic={arithmetic}")
    print(f"Measured loss={series-arithmetic}, predicted loss={loss}")
    missed_ratio = F(127, 128) + F(1, 128) / F(1, 1000)
    print(f"Midpoint flux / physical flux for the missed barrier: {missed_ratio}")
    if series - arithmetic != loss or missed_ratio != F(1127, 128):
        raise SystemExit("V0 rejected")
    print("V0 exact checks passed")


if __name__ == "__main__":
    main()
