"""Tied-time Kaplan–Meier survival and restricted mean operating time."""
from collections import Counter
from itertools import groupby

from identification import bounds
from naive import baselines, run_cli


def risk_table(sample):
    """Build tied risk sets with event/censor groups observed on the same day."""
    at_risk = len(sample)
    survival = 1.0
    steps = []
    for time, rows in groupby(sorted(sample), key=lambda pair: pair[0]):
        counts = Counter(event for _, event in rows)
        failures, censored = counts[1], counts[0]
        survival *= (at_risk - failures) / at_risk
        steps.append(dict(time=time, at_risk=at_risk, failures=failures,
                          censored=censored, survival=survival))
        at_risk -= failures + censored
    return steps


def integrate(steps, horizon):
    """Left-rectangle area through horizon; null for a positive unsupported tail."""
    previous, survival, area = 0, 1.0, 0.0
    for step in steps:
        time = step["time"]
        area += (min(time, horizon) - previous) * survival
        if time >= horizon:
            return area
        previous, survival = time, step["survival"]
    return area if survival == 0.0 else None


def estimate(sample, horizon):
    """Estimate restricted mean operating days and expose the tied risk sets."""
    steps = risk_table(sample)
    return dict(n=len(sample), horizon=horizon, km=integrate(steps, horizon),
                **baselines(sample, horizon), cohort_bounds=bounds(sample, horizon), risk_table=steps)


if __name__ == "__main__":
    run_cli(estimate)
