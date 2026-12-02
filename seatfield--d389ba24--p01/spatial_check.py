"""Post-review gain and distance controls, separate from the registered experiment."""
import argparse
import collections
from pathlib import Path
import numpy as np

from experiment import write_csv
from seatfield import DIRECT, RIDGE, Room, fit, identity, locations, score

RADII_CM = (0, 1, 3, 5, 10, 20, 40)


def fit_gain(responses):
    """Minimize the same regularized training loss over delayed scalar gains."""
    gain = sum(h[DIRECT] for h in responses)
    gain /= sum(h @ h for h in responses) + len(responses) * RIDGE
    return gain * identity()


def probes(cohort):
    yield "center", 0, 0, 0., 0.
    if cohort == "fresh":
        yield "axis-control", 1, 0, .01, 0.
    for radius in (RADII_CM[1:] if cohort == "fresh" else (10, 40)):
        for direction in range(8):
            angle = (direction + .5) * np.pi / 4
            yield "ring", radius, direction, radius/100*np.cos(angle), radius/100*np.sin(angle)


def analyze(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    groups = collections.defaultdict(list)
    for cohort, start in (("original", 100), ("fresh", 200)):
        for seed in range(start, start+24):
            room = Room.sample(seed)
            hs = [room.response(p, .65) for *_, p in list(locations(room))[:5]]
            filters = dict(single=fit(hs[:1]), gain5=fit_gain(hs), multi=fit(hs))
            for group, radius, direction, dx, dy in probes(cohort):
                h = room.response(room.seat + [dx, dy, 0.], .65)
                losses = {k: score(h, g)["error"] for k, g in filters.items()}
                row = dict(cohort=cohort, seed=seed, group=group, radius_cm=radius,
                           direction=direction, dx=dx, dy=dy, **losses)
                rows.append(row)
                groups[(cohort, group, radius)].append(row)
    write_csv(out/"control_seats.csv", rows)
    summary = []
    for (cohort, group, radius), cases in groups.items():
        means = {k: np.mean([r[k] for r in cases]) for k in filters}
        summary.append(dict(cohort=cohort, group=group, radius_cm=radius, n_seats=len(cases),
                            **means, multi_better_than_single=sum(r["multi"] < r["single"] for r in cases)))
    write_csv(out/"control_means.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    analyze(parser.parse_args().out)
