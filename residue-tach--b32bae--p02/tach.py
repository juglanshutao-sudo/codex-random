"""Three absolute-encoder readings, eight integer ticks, one unknown initial phase."""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

TAU = 2 * math.pi


def validate(case):
    if not isinstance(case, dict):
        raise ValueError("input must be a JSON object")
    times = case["times"]
    if (not isinstance(times, list) or len(times) != 3
            or any(type(t) is not int for t in times)
            or times[0] >= times[1] or times[1] >= times[2] or times[2] - times[0] != 8):
        raise ValueError("times must be three increasing integer ticks spanning eight ticks")
    angles = case["angles"]
    if (not isinstance(angles, list) or len(angles) != 3
            or any(type(y) not in (int, float) or not 0 <= y < 1 for y in angles)):
        raise ValueError("angles must be three finite absolute readings in [0,1) turns")
    lo, hi = case["window"]
    if any(type(x) not in (int, float) for x in (lo, hi)) or not -100 <= lo < hi <= 100:
        raise ValueError("window must be an increasing pair in [-100,100] turns/tick")
    kappa = case["kappa"]
    if type(kappa) not in (int, float) or not 0 <= kappa <= 1e12:
        raise ValueError("kappa must be a finite concentration in [0,1e12]")
    limit = case.get("rms_limit")
    if limit is not None and (type(limit) not in (int, float) or not 0 <= limit <= 0.5):
        raise ValueError("rms_limit must be in [0,0.5] turns")
    return times[1] - times[0], np.array(angles), lo, hi, kappa


def extrema(middle, angles, lo, hi):
    """Bracket every maximum via the alternating sign forced by the longest interval."""
    a, b = middle, 8 - middle
    y0, y1, y2 = angles.tolist()
    u, w, end = y1 - y0, y2 - y1, y2 - y0
    period = 1 / math.gcd(a, b)

    def derivative(v):
        return (a * math.sin(TAU * (u - a*v)) + b * math.sin(TAU * (w - b*v))
                + 8 * math.sin(TAU * (end - 8*v)))

    fundamental = []
    for n in range(8 // math.gcd(a, b)):
        left, right = (end + n - 0.25)/8, (end + n + 0.25)/8
        fundamental.append(brentq(derivative, left, right, xtol=8e-16))
    candidates = []
    # The roots use double precision. Snap only at floating-point resolution.
    tol = 16 * np.finfo(float).eps * max(1, abs(lo), abs(hi))
    for root in fundamental:
        for copy in range(math.floor((lo-root)/period), math.ceil((hi-root)/period) + 1):
            v = root + copy * period
            if abs(v-lo) <= tol:
                candidates.append((lo, "included_lower"))
            elif lo < v < hi and hi-v > tol:
                candidates.append((v, "interior"))
    if derivative(lo) < -1e-11 and not any(tag == "included_lower" for _, tag in candidates):
        candidates.append((lo, "included_lower"))

    upper_root = any(abs((hi-root) - round((hi-root)/period)*period) <= tol for root in fundamental)
    upper_competes = derivative(hi) > 1e-11 or upper_root
    return candidates, upper_competes


def peak_details(v, kind, ticks, angles, kappa):
    corrected = angles - v * ticks
    resultant = np.exp(1j * TAU * corrected).sum()
    phase = float(np.angle(resultant) / TAU % 1)
    unwrapped = phase + v*ticks
    residuals = (angles - unwrapped + 0.5) % 1 - 0.5
    crossing = np.diff(np.rint(unwrapped - angles).astype(int))
    return dict(speed=v, kind=kind, phase_at_first=phase,
                wraps=crossing.tolist(), predictions=(unwrapped % 1).tolist(),
                residuals=residuals.tolist(), rms_turns=float(np.sqrt(np.mean(residuals**2))),
                resultant=float(abs(resultant)), relative_log_likelihood=kappa*float(abs(resultant)))


def fit(case):
    middle, angles, lo, hi, kappa = validate(case)
    period = 1/math.gcd(middle, 8-middle)
    common = dict(window=[lo, hi], alias_period=period, units="turns, ticks, turns/tick")
    if kappa == 0:
        return dict(**common, status="uniform_likelihood", best_speeds=[], peaks=[],
                    continuum=[lo, hi], gap_log_likelihood=0.0, upper_limit=None)
    ticks = np.array([0, middle, 8])
    roots, upper_competes = extrema(middle, angles, lo, hi)
    peaks = [peak_details(v, kind, ticks, angles, kappa) for v, kind in roots]
    peaks.sort(key=lambda row: (-row["resultant"], row["speed"]))
    upper = peak_details(hi, "excluded_upper_limit", ticks, angles, kappa) if upper_competes else None
    # Compare resultants independently of concentration to preserve structural aliases.
    top = max([p["resultant"] for p in peaks] + ([upper["resultant"]] if upper else []))
    best = [p for p in peaks if top - p["resultant"] <= 2e-12]
    ordered = sorted([p["relative_log_likelihood"] for p in peaks], reverse=True)
    if upper and (not best or upper["resultant"] > best[0]["resultant"] + 2e-12):
        ordered.append(upper["relative_log_likelihood"])
        ordered.sort(reverse=True)
    if not best:
        status = "unattained_upper_limit"
    elif len(best) > 1:
        status = "tied_peaks"
    else:
        status = "unique_peak"
    model_ok = None
    if case.get("rms_limit") is not None and best:
        model_ok = all(p["rms_turns"] <= case["rms_limit"] for p in best)
    witness = None
    if len(best) > 1:
        pair = sorted(best, key=lambda row: row["speed"])[:2]
        witness = [dict(speed=p["speed"], angles=p["predictions"]) for p in pair]
    gap = (0.0 if len(best) > 1 else ordered[0] - ordered[1]) if len(ordered) > 1 else None
    return dict(**common, status=status, best_speeds=sorted(p["speed"] for p in best),
                gap_log_likelihood=gap, peaks=peaks, upper_limit=upper, tie_witness=witness,
                within_rms_limit=model_ok)


def nearest_arc(times, angles, lo, hi):
    tick = np.array([value - times[0] for value in times], dtype=float)
    centered = tick - tick.mean()
    speed = np.dot(centered, np.unwrap(angles, period=1)) / np.dot(centered, centered)
    return float(np.clip(speed, lo, np.nextafter(float(hi), float(lo))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="UTF-8 JSON measurement")
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"))
        result = fit(case)
        result["input"] = case
        result["nearest_arc_speed"] = nearest_arc(case["times"], case["angles"], *case["window"])
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as error:
        parser.exit(2, f"measurement error: {error}\n")


if __name__ == "__main__":
    main()
