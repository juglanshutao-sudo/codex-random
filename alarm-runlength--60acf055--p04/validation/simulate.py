"""A seeded independent live-stream check of first-alarm categories."""
import csv
import math
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alarm import metrics, prepare, propagate, read_design, schedule


def count_alarms(ps, start, length, rules, seed, samples):
    rng = random.Random(seed)
    counts = {family: Counter() for family in rules}
    c, r = rules["cusum"], rules["run"]
    for _ in range(samples):
        stops = {}
        total = minimum = last_good = 0
        for t, p in enumerate(ps, 1):
            defect = rng.random() < p
            if not defect:
                last_good = t
            total += c.up if defect else -c.down
            minimum = min(minimum, total)
            if total - minimum >= c.threshold:
                stops.setdefault("cusum", t)
            if t - last_good >= r.threshold:
                stops.setdefault("run", t)
        for fam in counts:
            t = stops.get(fam)
            category = ("no_alarm" if t is None else "early" if t < start
                        else "window" if t < start + length else "late")
            counts[fam][category] += 1
    return counts


def main():
    d = read_design(ROOT/"examples"/"shift.json")
    selected = prepare(d)[2]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "seed", "samples", "family", "category", "count",
                     "observed", "exact_model", "abs_error", "six_se_plus_one_count"])
    samples = 20000
    for name, p, length, seed in (("null", d.p0, 12, 90201), ("certain", Fraction(1), 3, 90202),
                                  ("one_step", Fraction(9, 10), 1, 90203)):
        ps = schedule(d, p, length)
        counts = count_alarms([float(x) for x in ps], d.start, length, selected, seed, samples)
        for fam, rule in selected.items():
            projected = metrics(propagate(rule, ps), d.start, length)
            for cat in ("early", "window", "late", "no_alarm"):
                count = counts[fam][cat]
                observed = count / samples
                expected = float(projected[cat])
                tolerance = 6 * math.sqrt(expected * (1-expected) / samples) + 1/samples
                error = abs(observed - expected)
                writer.writerow([name, seed, samples, fam, cat, count, f"{observed:.8f}",
                                 f"{expected:.12f}", f"{error:.12f}", f"{tolerance:.12f}"])
                assert error <= tolerance
                if expected in (0.0, 1.0):
                    assert error == 0


if __name__ == "__main__":
    main()
