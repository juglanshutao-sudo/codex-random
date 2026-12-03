"""Endpoint mean and variance derived from route geometry, independent of readouts."""
from bisect import bisect_right
from math import hypot, sqrt


def leverage(peg):
    a, b = peg["distance_pairs_m"]
    return abs((b[0]-b[1])-(a[0]-a[1]))


def interpolation_coefficients(station, knots):
    if station <= knots[0]:
        return ((0, 1.),)
    if station >= knots[-1]:
        return ((len(knots)-1, 1.),)
    right = bisect_right(knots, station)
    left = right-1
    fraction = (station-knots[left])/(knots[right]-knots[left])
    return ((left, 1-fraction), (right, fraction))


def endpoint_budget(cfg, sigma):
    spans, slopes, gaps = (cfg[key] for key in ("span_m","slope_mm_per_m","direction_gap_mm_per_m"))
    knots = cfg["calibration_stations"]
    read_sd = sqrt(2*len(spans))*sigma
    slope_sd = 2*sigma/leverage(cfg["peg"])
    direction = sum(g*s/2 for g,s in zip(gaps,spans))
    output = {}
    for layout, fractions in cfg["layouts"].items():
        q = [s*(2*f-1) for s,f in zip(spans,fractions)]
        common = sum(d*c for d,c in zip(q,slopes))
        first = [sum(q)] + [0.]*(len(knots)-1)
        interpolated = [0.]*len(knots)
        for k,d in enumerate(q,1):
            for j,w in interpolation_coefficients(k,knots):
                interpolated[j] += d*w
        for mode, weights in (("raw",[0.]*len(knots)),("first",first),("interpolated",interpolated)):
            drift = common-sum(w*slopes[k-1] for w,k in zip(weights,knots))
            cal_sd = slope_sd*sqrt(sum(w*w for w in weights))
            output[layout,mode] = dict(
                drift_bias_mm=drift, direction_bias_mm=direction, predicted_mean_mm=drift+direction,
                route_read_sd_mm=read_sd, calibration_sd_mm=cal_sd, predicted_sd_mm=hypot(read_sd,cal_sd),
                effective_ds_by_knot_m="|".join(f"{w:.12g}" for w in weights),
            )
    return output
