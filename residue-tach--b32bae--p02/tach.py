"""Three absolute-encoder readings, eight integer ticks, one unknown initial phase."""
import argparse
import json
import math
from fractions import Fraction
from functools import cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from precision import Profile, equivalent_bands, exact_scores, known_speed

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


def extrema(middle, angles, lo, hi, precise):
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
    count = len(fundamental)
    # A small slope or a nearby root triggers a more precise comparison, never rejection.
    tol = 32 * np.finfo(float).eps * max(1, abs(lo), abs(hi))

    @cache
    def direction(edge):
        d = derivative(edge)
        if abs(d) > 1e-10 * max(1, abs(edge)):
            return 1 if d > 0 else -1
        return precise().sign_at(edge)

    lower_band = upper_band = None
    for n, root in enumerate(fundamental):
        for copy in range(math.floor((lo-root)/period)-1, math.ceil((hi-root)/period)+2):
            v = root + copy * period
            band = n + copy * count
            if v < lo-tol or v > hi+tol:
                continue
            # At a maximum the derivative changes from positive to negative.
            if abs(v-lo) <= tol:
                lower_sign = direction(lo)
                if lower_sign == 0:
                    lower_band = band
                if lower_sign <= 0:
                    continue
            if abs(v-hi) <= tol:
                upper_sign = direction(hi)
                if upper_sign == 0:
                    upper_band = band
                if upper_sign >= 0:
                    continue
            if not lo < v < hi:
                v = float(precise().at(v, band)[0])
            candidates.append((v, "interior", band))
    if direction(lo) < 0 or lower_band is not None:
        candidates.append((lo, "included_lower", lower_band))
    if direction(hi) > 0 or upper_band is not None:
        candidates.append((hi, "excluded_upper_limit", upper_band))
    return candidates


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
    common = dict(window=[lo, hi], alias_period=period, units="turns, ticks, turns/tick",
                  inference_model="constant angular velocity",
                  dynamics_identified_by_three_readings=False)
    if kappa == 0:
        return dict(**common, status="uniform_likelihood", best_speeds=[], peaks=[],
                    continuum=[lo, hi], gap_log_likelihood=0.0, upper_limit=None)
    ticks = np.array([0, middle, 8])
    @cache
    def precise():
        return Profile(case)

    count = 8 // math.gcd(middle, 8-middle)
    mirrors = equivalent_bands(case, count)
    groups = {}
    aliases = {}
    for v, kind, band in extrema(middle, angles, lo, hi, precise):
        edge_scale = max(1, abs(lo), abs(hi))
        near_edge = kind == "interior" and min(abs(v-lo), abs(v-hi)) < 1e-13*edge_scale
        if near_edge:
            p = precise()
            exact_speed, _ = p.at(v, band)
            v = min(max(float(exact_speed), lo), float(np.nextafter(float(hi), float(lo))))
        row = peak_details(v, kind, ticks, angles, kappa)
        if near_edge:
            row["speed_decimal"] = p.m.nstr(exact_speed, p.m.dps-10)
        if band is None:
            alias = ("endpoint", Fraction(str(v)) % Fraction(1, math.gcd(middle,8-middle)))
            group = alias
        else:
            alias = ("stationary", band % count)
            group = ("stationary", mirrors[band % count])
        groups.setdefault(group, []).append((row, band))
        aliases[id(row)] = alias

    # Attainability is a property of a *speed*, while equality is a property of
    # its profile score. A truncated edge and a stationary peak can share a value.
    certificates = []
    approximate = sorted(members[0][0]["resultant"] for members in groups.values())
    if any(b-a < 1e-10 for a,b in zip(approximate,approximate[1:])):
        rational = {}
        for group,members in groups.items():
            for row,band in members:
                proven = known_speed(case, band, row["kind"], row["speed"])
                if proven is not None:
                    rational[group] = proven
                    break
        if len(rational) > 1:
            signatures = exact_scores(case,rational)
            values = {}
            for key,signature in signatures.items():
                values.setdefault(signature,[]).append(str(rational[key]))
            certificates = [dict(equal_speeds=speeds, method="exact cyclotomic reduction")
                            for speeds in values.values() if len(speeds)>1]
            merged = {}
            for group,members in groups.items():
                proven_group = ("exact_value", signatures[group]) if group in signatures else group
                merged.setdefault(proven_group,[]).extend(members)
            groups = merged

    # Rank distinct classes first; all exact periodic copies inherit the same score.
    scores = {group: members[0][0]["resultant"] for group,members in groups.items()}
    ordered = sorted(scores.values(), reverse=True)
    close = any(x-y < 1e-10 for x,y in zip(ordered,ordered[1:]))
    high_precision = close or kappa >= 1e8 or min(ordered) < 1e-8
    if high_precision:
        profile = precise()
        for group,members in groups.items():
            row, band = members[0]
            speed, z = profile.at(row["speed"], band)
            scores[group] = abs(z)
            for item, _ in members:
                item["relative_log_likelihood_decimal"] = profile.m.nstr(
                    scores[group] * profile.m.mpf(str(kappa)), 45)
                # At an almost vanishing resultant the float phase loses precision.
                if scores[group] < 1e-8 and item is row:
                    phase = float(profile.m.arg(z) / (2*profile.m.pi) % 1)
                    unwrapped = phase + float(speed)*ticks
                    residuals = (angles-unwrapped+.5) % 1-.5
                    item.update(phase_at_first=phase, predictions=(unwrapped%1).tolist(),
                                wraps=np.diff(np.rint(unwrapped-angles).astype(int)).tolist(),
                                residuals=residuals.tolist(), rms_turns=float(np.sqrt(np.mean(residuals**2))))
    ranked = sorted(scores, key=scores.get, reverse=True)
    first = scores[ranked[0]]
    uncertain = (high_precision and len(ranked) > 1
                 and first - scores[ranked[1]] <= precise().m.eps * 2048)
    rows = []
    for group in ranked:
        for row, _ in groups[group]:
            row["resultant"] = float(scores[group])
            row["relative_log_likelihood"] = float(scores[group] * kappa)
            row["log_gap_from_supremum"] = float((first - scores[group]) * kappa)
            rows.append(row)
    upper = next((r for r in rows if r["kind"] == "excluded_upper_limit"), None)
    peaks = [r for r in rows if r["kind"] != "excluded_upper_limit"]
    best = [r for r,_ in groups[ranked[0]] if r is not upper] if not uncertain else []
    if uncertain:
        status = "unresolved_peak_order"
    elif not best:
        status = "unattained_upper_limit"
    elif len(best) > 1:
        status = "tied_peaks"
    else:
        status = "unique_peak"
    model_ok = None
    if case.get("rms_limit") is not None and best:
        model_ok = all(p["rms_turns"] <= case["rms_limit"] for p in best)
    witness = None
    for i,p in enumerate(best):
        partner = next((q for q in best[i+1:] if aliases[id(q)] == aliases[id(p)]), None)
        if partner:
            witness = [dict(speed=r["speed"], angles=r["predictions"]) for r in (p,partner)]
            break
    comparison = peaks if best else rows
    gap = comparison[1]["log_gap_from_supremum"] if len(comparison)>1 and not uncertain else None
    return dict(**common, status=status, best_speeds=sorted(p["speed"] for p in best),
                gap_log_likelihood=gap, peaks=peaks, upper_limit=upper, tie_witness=witness,
                within_rms_limit=model_ok, equal_score_certificates=certificates,
                upper_limit_shares_attained_optimum=(
                    None if uncertain or upper is None else
                    bool(best and any(r is upper for r,_ in groups[ranked[0]]))))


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
