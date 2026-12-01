"""V0 checks the principal-angle operation on artificial inputs straddling RA=0."""
from math import remainder

if __name__ == "__main__":
    for longitude, ascension, expected in [(359.9, 0.1, -0.8), (0.1, 359.9, 0.8), (0, 0, 0)]:
        angle = longitude - ascension
        eot = 4 * remainder(angle, 360)
        assert abs(eot - expected) < 1e-10
        print(f"Lmean={longitude:g} RA={ascension:g} naive_min={4*angle:g} wrapped_min={eot:g}")
