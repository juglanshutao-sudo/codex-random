"""V0. One reed versus four reeds, one finite charge, no pumping."""
import json


def empty_time(reeds, step):
    air = 0.6
    ticks = 0
    while air > 1e-12:
        air = max(0, air - step * (0.02 + reeds * 0.16))
        ticks += 1
    return round(ticks * step, 4)


if __name__ == "__main__":
    rows = {f"{r} reed(s)": [empty_time(r, t) for t in (0.01, 0.005, 0.001)]
            for r in (1, 4)}
    assert rows["4 reed(s)"][-1] < rows["1 reed(s)"][-1] / 3
    print(json.dumps({"step_seconds": [0.01, 0.005, 0.001], "empty_seconds": rows}, indent=2))
