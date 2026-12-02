"""Cross-check the study from differential force balance using explicit RK4."""
import argparse
import csv
import json
from math import hypot
from pathlib import Path


def integrated_sag(q, steps):
    """Integrate y'=p, p'=q sqrt(1+p²), center to support, L=1 and q=wL/H."""
    h = 0.5 / steps
    y = p = 0.0
    for _ in range(steps):
        a = q * hypot(1, p)
        p2 = p + h * a / 2
        b = q * hypot(1, p2)
        p3 = p + h * b / 2
        c = q * hypot(1, p3)
        p4 = p + h * c
        d = q * hypot(1, p4)
        y += h * (p + 2 * p2 + 2 * p3 + p4) / 6
        p += h * (a + 2 * b + 2 * c + d) / 6
    return y


def critical_resolution(q, steps):
    r = integrated_sag(q, steps)
    b = abs(1 - q / (8 * r))
    # First endpoint to reach the tension error magnitude b defines the boundary.
    up = integrated_sag(q / (1 + b), steps)
    down = integrated_sag(q / (1 - b), steps)
    return min(r - up, down - r)


def crossing(error, steps):
    left, right = .01, 2.4
    if not critical_resolution(left, steps) < error < critical_resolution(right, steps):
        raise ValueError("independent root not bracketed")
    for _ in range(50):
        middle = (left + right) / 2
        if critical_resolution(middle, steps) < error:
            left = middle
        else:
            right = middle
    return integrated_sag((left + right) / 2, steps)


def run(study):
    cases = []
    for case, span, c, published, rounding in [
        ("tbcat-001", 400, 2000, .00834, .000005),
        ("tbcat-002", 1000, 1000, 2.626, .0005),
    ]:
        sag = span * integrated_sag(span / c, 128)
        projected = span**2 / (8 * c)
        cases.append(dict(case=case, span_m=span, C_m=c, rk4_sag_m=sag,
                          parabolic_sag_m=projected, sag_deficit_m=sag - projected,
                          published_deficit_m=published, rounding_m=rounding))
    with (study / "crossings.csv").open() as f:
        roots = [r for r in csv.DictReader(f) if float(r["span_m"]) == 100]
    checks = []
    for row in roots:
        error = float(row["resolution_ratio"])
        checks.append(dict(resolution_ratio=error, analytic=float(row["root"]),
                           rk4_16=crossing(error, 16), rk4_64=crossing(error, 64),
                           rk4_128=crossing(error, 128)))
    return dict(method="RK4 force equilibrium, dimensionless half span, 16/64/128 steps",
                published_source="https://openohl.ch/docs/validation/textbook.html",
                published_cases=cases, crossovers=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=Path(__file__).parent / "evidence/v1")
    print(json.dumps(run(parser.parse_args().study), indent=2))
