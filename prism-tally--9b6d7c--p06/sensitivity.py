"""Distance-error sensitivity for an equal-weight variable-radius inventory."""
import math
from decimal import Decimal
from fractions import Fraction

from inventory import InputError, TIE, distance_squared, limit_squared, number


def sign(value):
    return (value > 0) - (value < 0)


def compare_with_padding(a_sq, b_sq, padding):
    """Return sign(sqrt(a_sq) - sqrt(b_sq) - padding), using rationals."""
    difference = a_sq - b_sq - padding ** 2
    if difference < 0:
        return -1
    return sign(difference ** 2 - 4 * padding ** 2 * b_sq)


def weight(side, boundary):
    return TIE[boundary] if side == 0 else float(side > 0)


def analyze(report, error_text):
    error = number(error_text, "horizontal-error-ft")
    if error < 0:
        raise InputError("horizontal-error-ft: must be nonnegative")
    points = report["points"]
    factors = {}
    for p in points:
        raw = p.get("baf_input", format(Decimal(str(p["baf_ft2_ac"])), "f"))
        factors[p["point"]] = Fraction(raw)
    policy = report["boundary_policy"]
    candidates = []
    measured = 0
    lower, upper = [], []
    n = len(points)
    for t in report["trees"]:
        low = high = t["weight"]
        h_sq = distance_squared(t)
        if h_sq is not None:
            measured += 1
            r_sq = limit_squared(Fraction(t["dbh_in"]), factors[t["point"]])
            # Far end H+E gives the lowest inclusion. Floor the near end at zero:
            # since R>0, comparing R+E with H has the same result.
            low = weight(compare_with_padding(r_sq, h_sq, error), policy)
            high = weight(-compare_with_padding(h_sq, r_sq, error), policy)
        baf, full_tpa = t["baf_ft2_ac"], t["full_expansion_tpa"]
        lower.append((low * baf, low * full_tpa))
        upper.append((high * baf, high * full_tpa))
        if low != high:
            candidates.append({
                "point": t["point"], "tree": t["tree"], "species": t["species"],
                "source_line": t["source_line"], "basis": t["basis"],
                "margin_ft": t["margin_ft"], "current_weight": t["weight"],
                "far_weight": low, "near_weight": high,
                "stand_ba_span_ft2_ac": (high - low) * baf / n,
                "stand_tpa_span": (high - low) * full_tpa / n,
            })
    # Rank by the potential swing in the stand basal area; break ties using TPA.
    candidates.sort(key=lambda c: (-c["stand_ba_span_ft2_ac"], -c["stand_tpa_span"],
                                   c["point"], c["tree"]))

    def endpoint(pairs):
        return {"ba_ft2_ac": math.fsum(a for a, _ in pairs) / n,
                "tpa": math.fsum(b for _, b in pairs) / n}

    return {"format": "prism-sensitivity/1", "source_cards": report["sources"],
            "horizontal_error_ft": error_text, "boundary_policy": policy, "points": n,
            "measured_trees": measured, "prism_only_trees": len(report["trees"]) - measured,
            "current": {key: report["stand"][key] for key in ("ba_ft2_ac", "tpa")},
            "all_far": endpoint(lower), "all_near": endpoint(upper),
            "remeasure": candidates}


def display(result):
    print(f"Horizontal distance ±{result['horizontal_error_ft']} ft · {result['points']} points "
          f"· boundary {result['boundary_policy']}")
    print("Scenario            ft²/ac     trees/ac")
    for key in ("all_far", "current", "all_near"):
        row = result[key]
        print(f"{key:16} {row['ba_ft2_ac']:9.3f} {row['tpa']:12.3f}")
    print(f"\nRemeasure {len(result['remeasure'])} / {result['measured_trees']} measured trees "
          f"· {result['prism_only_trees']} sighting-only held fixed")
    if result["remeasure"]:
        print("POINT / TREE  |  FAR → NEAR WEIGHT  |  STAND SPAN (ft²/ac, trees/ac)")
    for c in result["remeasure"]:
        print(f"{c['point']} / {c['tree']}  |  {c['far_weight']:g} → {c['near_weight']:g}  |  "
              f"{c['stand_ba_span_ft2_ac']:.4f}, {c['stand_tpa_span']:.4f}")
