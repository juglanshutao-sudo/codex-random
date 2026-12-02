"""V0 feasibility probe; independent seeds, no observations from the main experiment."""

import math
import random
import statistics

from detectors import Scores, WARMUP


def trial(rng, shift, limits=(math.inf, math.inf)):
    detector = Scores()
    maxima = [-math.inf, -math.inf]
    first = [None, None]
    for index in range(1, WARMUP + 181):
        x = rng.gauss(0, 1) + (shift if index >= 229 else 0.0)
        scores = detector.update(x)
        if scores is None:
            continue
        for i, score in enumerate(scores):
            maxima[i] = max(maxima[i], score)
            if first[i] is None and score > limits[i]:
                first[i] = index
    return maxima, first


def main():
    cal = random.Random("p04-v0-health")
    peaks = [trial(cal, 0)[0] for _ in range(320)]
    gates = [sorted(col)[303] for col in zip(*peaks)]
    check = random.Random("p04-v0-audit")
    alarms = [trial(check, 0, gates)[1] for _ in range(320)]
    rates = [sum(t is not None for t in col)/320 for col in zip(*alarms)]
    test = random.Random("p04-v0-shift")
    events = [trial(test, .5, gates)[1] for _ in range(180)]
    at_risk = [pair for pair in events if all(t is None or t >= 229 for t in pair)]
    waits = [[81 if t is None else t - 228 for t in col] for col in zip(*at_risk)]
    print("V0 samples: 320 calibration, 320 null audit, 180 paired shifts")
    print("thresholds PH/window:", *[round(x, 6) for x in gates])
    print("null shiftwise false alarm fractions:", *rates)
    print("paired survivors:", len(at_risk))
    print("restricted wait PH/window:", *[round(statistics.mean(w),3) for w in waits])


if __name__ == "__main__":
    main()
