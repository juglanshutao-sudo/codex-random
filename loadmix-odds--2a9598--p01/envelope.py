"""Sharp bounds and exact direction fractions over a rectangle of load shares."""
from fractions import Fraction as F
from itertools import product

from model import mix


def interval(values):
    lo, hi = map(F, values)
    if not 0 <= lo <= hi <= 1:
        raise ValueError("each mix range must satisfy 0 <= lower <= upper <= 1")
    return lo, hi


def direction_law(minimum, old_span, new_span):
    """Law of the sign of minimum + Uniform(0,old_span) + Uniform(0,new_span)."""
    if not old_span and not new_span:
        return {"lower": F(minimum < 0), "tie": F(minimum == 0), "higher": F(minimum > 0)}
    distance = -minimum
    if old_span and new_span:
        # Inclusion-exclusion clips the area of a right triangle at both box edges.
        square = lambda x: max(F(0), x) ** 2
        lower = (square(distance) - square(distance - old_span) - square(distance - new_span)
                 + square(distance - old_span - new_span)) / (2 * old_span * new_span)
    else:
        lower = min(F(1), max(F(0), distance / (old_span + new_span)))
    return {"lower": lower, "tie": F(0), "higher": 1-lower}


def envelope(case, old_range, new_range):
    old_range, new_range = interval(old_range), interval(new_range)
    old, new = case.risks()
    corners = [{"old_mix": u, "new_mix": v, "crude_difference": mix(*new,v) - mix(*old,u)}
               for u,v in product(old_range, new_range)]
    minimum = min(corners, key=lambda c:c["crude_difference"])
    maximum = max(corners, key=lambda c:c["crude_difference"])
    old_span = abs(old[1]-old[0]) * (old_range[1]-old_range[0])
    new_span = abs(new[1]-new[0]) * (new_range[1]-new_range[0])
    law = direction_law(minimum["crude_difference"], old_span, new_span)
    opposite = None
    if case.odds_ratio != 1:
        opposite = law["lower" if case.odds_ratio > 1 else "higher"]
    return {"old_range": old_range, "new_range": new_range,
            "minimum": minimum, "maximum": maximum,
            "direction_share": law, "opposite_to_conditional_share": opposite}
