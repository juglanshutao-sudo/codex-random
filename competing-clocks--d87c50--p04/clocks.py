"""Nonparametric competing-risks estimation for one nonrepairable fleet."""
import argparse
import bisect
import csv
import math
import random
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import NamedTuple

SCENARIOS = {"strong": (0.20, 0.0), "weak": (0.005, 0.0), "staggered": (0.20, 0.75)}
BEARING_RATE = 0.12
LOSS_RATE = 0.035
SEED_BASE = 2026120104000

def seed_for(scenario, replicate):
    return SEED_BASE + 1000 * list(SCENARIOS).index(scenario) + replicate


def exact(bearing, controller, horizon):
    total = bearing + controller
    return -bearing * math.expm1(-total * horizon) / total if total else 0.0


def simulate(scenario, seed, size):
    if size < 1:
        raise ValueError("fleet size must be positive")
    controller, early_probability = SCENARIOS[scenario]
    rng = random.Random(seed)
    data = []
    for _ in range(size):
        bearing_time = -math.log1p(-rng.random()) / BEARING_RATE
        controller_time = -math.log1p(-rng.random()) / controller
        loss_time = -math.log1p(-rng.random()) / LOSS_RATE
        cap = 2.0 if rng.random() < early_probability else 6.0
        time = min(bearing_time, controller_time, loss_time, cap)
        cause = 1 if time == bearing_time else 2 if time == controller_time else 0
        data.append((time, cause))
    return data


class Point(NamedTuple):
    risk: int
    aj: float | None
    other: float | None
    survival: float | None
    net: float | None


@dataclass(frozen=True)
class Curve:
    times: tuple
    points: tuple
    size: int

    def at(self, horizon):
        if not math.isfinite(horizon) or horizon < 0:
            raise ValueError("horizon must be finite and nonnegative")
        index = bisect.bisect_right(self.times, horizon) - 1
        if index < 0:
            return Point(self.size, 0.0, 0.0, 1.0, 0.0)
        point = self.points[index]
        next_exit = bisect.bisect_left(self.times, horizon)
        if next_exit < len(self.times):
            return point._replace(risk=self.points[next_exit].risk)
        # Exhausted event-free mass identifies the eventual first-failure mix.
        # The bearing-only curve has its own exhaustion condition.
        supported = point.survival == 0
        return Point(0, point.aj if supported else None, point.other if supported else None,
                     point.survival if supported else None, 1.0 if point.net == 1 else None)


def curve(observations):
    counts = defaultdict(lambda: [0, 0, 0])
    risk = 0
    for time, cause in observations:
        if not math.isfinite(time) or time < 0 or cause not in (0, 1, 2):
            raise ValueError("expected finite nonnegative times and cause codes 0, 1 or 2")
        counts[time][cause] += 1
        risk += 1
    if not risk:
        raise ValueError("empty fleet")
    size = risk
    aj = other = 0.0
    survival = net_survival = 1.0
    times = tuple(sorted(counts))
    points = []
    for time in times:
        censored, bearing, controller = counts[time]
        aj += survival * bearing / risk
        other += survival * controller / risk
        survival *= (risk - bearing - controller) / risk
        net_survival *= (risk - bearing) / risk
        if abs(aj + other + survival - 1.0) > 1e-12:
            raise ArithmeticError("probability mass lost")
        points.append(Point(risk, aj, other, survival, 1.0 - net_survival))
        risk -= bearing + controller + censored
    return Curve(times, tuple(points), size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("estimate", help="estimate at times from a time,cause CSV")
    inspect.add_argument("file")
    inspect.add_argument("horizons", nargs="+", type=float)
    replay = sub.add_parser("replay", help="emit raw records of one registered fleet to stdout")
    replay.add_argument("scenario", choices=SCENARIOS)
    replay.add_argument("replicate", type=int, choices=range(512), metavar="0..511")
    args = parser.parse_args()
    output = csv.writer(sys.stdout, lineterminator="\n")
    if args.command == "replay":
        output.writerow(("time", "cause"))
        output.writerows(simulate(args.scenario, seed_for(args.scenario, args.replicate), 320))
        return
    try:
        with open(args.file, newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"time", "cause"} <= set(reader.fieldnames or []):
                raise ValueError("CSV must include time,cause")
            fit = curve((float(r["time"]), int(r["cause"])) for r in reader)
        estimates = [fit.at(h) for h in args.horizons]
    except (ValueError, TypeError, OSError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")
    output.writerow(("horizon", "at_risk_before", "aj_bearing", "aj_controller", "event_free",
                     "one_minus_km"))
    for h, point in zip(args.horizons, estimates):
        output.writerow((h, *point))


if __name__ == "__main__":
    main()
