"""Cross-grain floating-panel geometry. All internal lengths are exact rationals."""
from decimal import Decimal, localcontext
from fractions import Fraction as F
from math import ceil, floor
import re

# FPL–GTR–282 ch. 13, table 13–5. Order is radial, tangential.
COEFFICIENTS = {
    "black_cherry": ("0.00126", "0.00248"),
    "black_walnut": ("0.00190", "0.00274"),
    "eastern_white_pine": ("0.00071", "0.00212"),
    "northern_red_oak": ("0.00137", "0.00304"),
    "sugar_maple": ("0.00165", "0.00353"),
    "white_fir": ("0.00112", "0.00245"),
    "white_oak": ("0.00194", "0.00376"),
}
SIDES = ("left", "right")
REFERENCE = "USDA FPL-GTR-282, ch. 13, Eq. 13-3 & Table 13-5"
NUMBER = re.compile(r"[+-]?(?:\d{1,12}(?:\.\d{1,12})?|\.\d{1,12}|\d{1,12}/[1-9]\d{0,11})\Z")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected an object containing " + ", ".join(required))
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"field mismatch: missing={sorted(missing)}, unknown={sorted(extra)}")


def number(value, name, *, positive=False):
    token = str(value)
    if not NUMBER.fullmatch(token):
        raise ValueError(f"{name}: expected a decimal or quoted fraction (up to 12 digits per part)")
    value = F(token)
    if value < 0 or (positive and value == 0):
        raise ValueError(f"{name}: expected {'positive' if positive else 'nonnegative'} value")
    return value


def parse(job):
    fields(job, ("unit", "panel", "moisture", "frame", "fit", "tolerance", "increment"), ("name", "trial"))
    if job["unit"] not in ("mm", "in"):
        raise ValueError("unit: use mm or in for all lengths")
    if "name" in job and (not isinstance(job["name"], str) or not job["name"].isprintable()):
        raise ValueError("name: expected printable text")
    panel = job["panel"]
    fields(panel, ("species", "grain"))
    if not isinstance(panel["species"], str) or panel["species"] not in COEFFICIENTS:
        raise ValueError("panel.species: missing coefficient; choose from " + ", ".join(COEFFICIENTS))
    if panel["grain"] not in ("radial", "tangential"):
        raise ValueError("panel.grain: use radial or tangential across the board width")
    coefficient = F(COEFFICIENTS[panel["species"]][panel["grain"] == "tangential"])
    numbers = {}
    for section, keys in (("moisture", ("dry", "shop", "wet")),
                          ("frame", ("opening", "left", "right")),
                          ("fit", ("engagement", "clearance")),
                          ("tolerance", ("opening", "groove", "cut"))):
        fields(job[section], keys)
        numbers[section] = {key: number(job[section][key], f"{section}.{key}") for key in keys}
    mc, frame, tol = numbers["moisture"], numbers["frame"], numbers["tolerance"]
    if not (6 <= mc["dry"] <= mc["wet"] <= 14 and 6 <= mc["shop"] <= 14):
        raise ValueError("moisture: require 6 <= dry <= wet <= 14 and shop between 6 and 14")
    if frame["opening"] <= tol["opening"] or min(frame[s] for s in SIDES) <= tol["groove"]:
        raise ValueError("frame: minimum opening and each minimum groove depth must be positive")
    if numbers["fit"]["engagement"] == 0:
        raise ValueError("fit.engagement: require positive edge engagement")
    numbers["increment"] = number(job["increment"], "increment", positive=True)
    numbers["trial"] = number(job["trial"], "trial", positive=True) if "trial" in job else None
    return numbers, coefficient


def width_factor(coefficient, moisture, shop):
    return 1 + coefficient * (moisture - shop)


def check(cut, error, factors, frame, tol, fit):
    """Independent forward geometry at each end of the envelope."""
    states = {}
    for state, factor in factors.items():
        width_min = (cut - error) * factor
        width_max = (cut + error) * factor
        engagement_min = (width_min - frame["opening"] - tol["opening"]) / 2
        engagement_max = (width_max - frame["opening"] + tol["opening"]) / 2
        edges = {}
        for side in SIDES:
            clearance = frame[side] - tol["groove"] - engagement_max
            edges[side] = {"engagement_min": engagement_min, "clearance_min": clearance,
                           "engagement_margin": engagement_min - fit["engagement"],
                           "clearance_margin": clearance - fit["clearance"]}
        states[state] = {"width_min": width_min, "width_max": width_max, "edges": edges}
    passes = all(min(edge["engagement_margin"], edge["clearance_margin"]) >= 0
                 for state in states.values() for edge in state["edges"].values())
    return {"cut": cut, "cut_error": error, "passes": passes, "states": states}


def solve(job):
    values, coefficient = parse(job)
    frame, tol, fit, mc = (values[k] for k in ("frame", "tolerance", "fit", "moisture"))
    factors = {state: width_factor(coefficient, mc[state], mc["shop"]) for state in ("dry", "shop", "wet")}
    bounds = []
    for state, factor in factors.items():
        minimum = (frame["opening"] + tol["opening"] + 2 * fit["engagement"]) / factor + tol["cut"]
        for side in SIDES:
            room = frame[side] - tol["groove"] - fit["clearance"]
            maximum = (frame["opening"] - tol["opening"] + 2 * room) / factor - tol["cut"]
            bounds.append({"state": state, "side": side, "minimum": minimum, "maximum": maximum})
    lower = max(b["minimum"] for b in bounds)
    upper = min(b["maximum"] for b in bounds)
    increment = values["increment"]
    first, last = ceil(lower / increment), floor(upper / increment)
    result = {
        "name": job.get("name", "Floating panel"), "unit": job["unit"], "panel": job["panel"],
        "coefficient": coefficient, "basis": REFERENCE, "moisture_pct": mc,
        "factor": factors, "frame": frame, "fit": fit, "tolerance": tol,
        "assumptions": ["fixed opening", "panel centered on face opening",
                        "independent symmetric size tolerances", "linear USDA 6–14% MC"],
        "continuous": {"minimum": lower, "maximum": upper, "bounds": bounds,
                       "limiting_minimum": [b for b in bounds if b["minimum"] == lower],
                       "limiting_maximum": [b for b in bounds if b["maximum"] == upper]},
        "grid": {"increment": increment, "first_at_or_above_min": first * increment,
                 "last_at_or_below_max": last * increment, "count": max(0, last - first + 1)},
    }
    if lower > upper:
        result.update(status="infeasible_continuous", witness={"lower_exceeds_upper_by": lower - upper})
    elif first > last:
        result.update(status="infeasible_grid", witness={"below_lower": last * increment,
                                                        "above_upper": first * increment})
    else:
        # Choose the nearest eligible grid mark to the continuous midpoint, ties toward the smaller cut.
        midpoint = (lower + upper) / (2 * increment)
        tick = min(last, max(first, ceil(midpoint - F(1, 2))))
        result.update(status="feasible", recommendation=check(tick * increment, tol["cut"], factors, frame, tol, fit))
    if values["trial"] is not None:
        trial = values["trial"]
        result["measured_trial"] = check(trial, 0, factors, frame, tol, fit)
        result["measured_trial"]["on_grid"] = (trial / increment).denominator == 1
    return result


def exact(q):
    if not isinstance(q, F):
        raise TypeError("not a rational")
    denominator = q.denominator
    for prime in (2, 5):
        while denominator % prime == 0:
            denominator //= prime
    if denominator != 1:
        return str(q)
    with localcontext() as ctx:
        ctx.prec = len(str(abs(q.numerator))) + q.denominator.bit_length() + 2
        return format(Decimal(q.numerator) / Decimal(q.denominator), 'f')
