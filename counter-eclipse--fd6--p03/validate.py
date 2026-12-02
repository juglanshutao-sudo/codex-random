"""Analytic controls for stationary exposure counts, separate from inversion."""
import argparse
import json
import math
import statistics

from counter import exposure, seed_for


def theory(rate, tau, duration, model):
    if model == "prolongable":
        mean_rate = rate * math.exp(-rate * tau)
        span = min(duration, tau)
        variance = mean_rate * duration - mean_rate**2 * (2*duration*span - span**2)
    else:
        mean_rate = rate / (1 + rate*tau)
        # Any interval shorter than one dead time holds at most one detection.
        variance = mean_rate*duration*(1 - mean_rate*duration) if duration <= tau else None
    return mean_rate * duration, variance


def controls():
    rows = []
    for model in ("prolongable", "nonprolongable"):
        for rate, tau, duration, n in ((2.3, 1., .25, 6000), (1.7, 1., 400., 640),
                                        (.6, 0., 50., 1200)):
            counts = [exposure(rate, tau, duration, duration/2, model,
                               seed_for("analytic-control", model, rate, duration, i))[0]
                      for i in range(n)]
            expected, var = theory(rate, tau, duration, model)
            mean, variance = statistics.mean(counts), statistics.variance(counts)
            se = (variance / n)**.5
            z = (mean - expected) / se
            rows.append(dict(model=model, rate=rate, tau=tau, duration=duration, n=n,
                             mean=mean, expected_mean=expected, mean_standard_error=se,
                             standardized_mean_difference=z, variance=variance,
                             expected_variance=var, empirical_fano=variance/mean))
    return rows


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.parse_args()
    print(json.dumps(controls(), indent=2))
