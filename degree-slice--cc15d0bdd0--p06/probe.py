"""V0: a synthetic recorder with two days of identical extremes."""
import math


def probe():
    base, cap = 10, 20
    print("Two days range from 4 to 24 °C. Bounds are 10 and 20 °C.")
    for name, trace in [
        ("brief hot peak", [4] * 11 + [14, 24, 14] + [4] * 11),
        ("long warm spell", [4, 14] + [24] * 21 + [14, 4]),
    ]:
        # Independent one-minute midpoint quadrature on hourly linear segments.
        minutes = (a + (b-a)*(i+0.5)/60
                   for a, b in zip(trace, trace[1:]) for i in range(60))
        heat = sum(min(max(t-base, 0), cap-base) for t in minutes) / 1440
        print(f"{name:16s} hourly reference = {heat:.5f} °C·d")
    for name, shape in [
        ("triangle", lambda t: 4+20*(1-abs(2*t-1))),
        ("sine", lambda t: 14-10*math.cos(2*math.pi*t)),
    ]:
        values = [shape((i+0.5)/1440) for i in range(1440)]
        heat = sum(min(max(t-base, 0), cap-base) for t in values)/1440
        print(f"{name:16s} both extrema estimates = {heat:.5f} °C·d")


if __name__ == "__main__":
    probe()
