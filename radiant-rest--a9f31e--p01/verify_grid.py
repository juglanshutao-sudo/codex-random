"""Certify the declared grid against the antiderivative of 1/(x**4-1)."""
import csv
import math
from pathlib import Path


def closed_time(d, f):
    """Difference of primitive values, evaluated without close-argument subtraction."""
    # x = T / Ta; start x = 1+d, end x = 1+d*f.
    delta = d * (1-f)
    log_term = math.log1p(2*(1-f)/((2+d)*f))
    angle = math.atan(delta/(1+(1+d)*(1+d*f)))
    return log_term/4 - angle/2


def verify(directory):
    points = set()
    delta_set, fraction_set = set(), set()
    worst = 0.0
    counts = {"ambient": 0, "initial": 0}
    with (Path(directory) / "errors.csv").open(encoding="utf-8", newline="") as handle:
        for index, row in enumerate(csv.DictReader(handle), 2):
            try:
                d = float(row["initial_excess_over_ambient"])
                f = float(row["remaining_fraction"])
                exact = closed_time(d, f)
                saved, high, low = (float(row["tau_" + k]) for k in ("nonlinear", "ambient", "initial"))
                # Rebuild both endpoint models independently of the generator.
                L = -math.log(f)
                endpoints = (L/4, L/((2+d)*(1+(1+d)**2)))
                if not (0 < d <= 3 and .001 <= f <= .99 and 0 < low <= saved <= high
                        and low <= exact <= high and (d, f) not in points):
                    raise ValueError("invalid domain, bracket or repeated point")
                differences = [abs(saved/exact-1)]
                for method, stored, derived in zip(counts, (high, low), endpoints):
                    delta = 100 * (derived/exact-1)
                    if not math.isclose(float(row["error_pct_" + method]), delta, abs_tol=1e-9, rel_tol=1e-10):
                        raise ValueError("inconsistent signed error for " + method)
                    counts[method] += abs(delta) <= 5
                    differences.append(abs(stored/derived-1))
                worst = max(worst, *differences)
                if worst > 1e-8:
                    raise ValueError("relative time discrepancy exceeds 1e-8")
            except (ValueError, KeyError, ZeroDivisionError, OverflowError) as exc:
                raise ValueError(f"errors.csv line {index}: {exc}") from exc
            points.add((d, f))
            delta_set.add(d)
            fraction_set.add(f)
    if len(delta_set) != 65 or len(fraction_set) != 49 or len(points) != 65 * 49:
        raise ValueError("incomplete 65 × 49 grid")
    for values, low, high in ((delta_set, .001, 3.), (fraction_set, .001, .99)):
        for i, v in enumerate(sorted(values)):
            expected = low*(high/low)**(i/(len(values)-1))
            if not math.isclose(v, expected, rel_tol=2e-14):
                raise ValueError("grid coordinate differs from protocol")
    return {"verified_points": len(points), "max_relative_time_discrepancy": worst,
            "within_5pct_recounted": counts}
