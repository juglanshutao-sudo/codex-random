"""Locate sign-changing GZ roots within sampled heel intervals."""
from itertools import groupby

ANGLE_TOL_DEG = 1e-8


def crossing(left, right, evaluate, gz_tol):
    a, b = left.heel, right.heel
    original = [a, b]
    sign_a = left.gz > 0
    for _ in range(64):
        if b - a <= ANGLE_TOL_DEG:
            break
        mid = (a + b) / 2
        value = evaluate(mid)
        if value == 0:
            a = b = mid
            break
        if (value > 0) == sign_a:
            a = mid
        else:
            b = mid
    root = (a + b) / 2
    # Probe close to the root and inside its original sign-changing bracket.
    h = min(.001, (root - original[0]) / 2, (original[1] - root) / 2)
    classification, slope = "indeterminate", None
    if root - h < root < root + h:
        before, after = evaluate(root - h), evaluate(root + h)
        slope = (after - before) / (2 * h)
        if before < -gz_tol and after > gz_tol:
            classification = "stable"
        elif before > gz_tol and after < -gz_tol:
            classification = "unstable"
    return {"kind": "crossing", "classification": classification, "heel_deg": root,
            "sample_bracket_deg": original, "refined_bracket_deg": [a, b],
            "GZ_m": evaluate(root), "local_slope_m_per_deg": slope, "slope_probe_deg": h}


def analyze(states, evaluate, length_scale):
    """Inspect resolved crossings and contiguous clusters of near-zero samples."""
    tolerance = 1e-11 * length_scale
    events = []
    for near, grouped in groupby(enumerate(states), lambda row: abs(row[1].gz) <= tolerance):
        group = list(grouped)
        if not near:
            for (_, left), (_, right) in zip(group, group[1:]):
                if (left.gz > 0) != (right.gz > 0):
                    events.append(crossing(left, right, evaluate, tolerance))
            continue
        first, last = group[0][0], group[-1][0]
        left = states[first - 1] if first > 0 else None
        right = states[last + 1] if last + 1 < len(states) else None
        if first == last and left and right and (left.gz > 0) != (right.gz > 0):
            events.append(crossing(left, right, evaluate, tolerance))
            continue
        if first != last:
            kind = "near_zero_band"
        elif len(states) == 1:
            kind = "single_sample_candidate"
        elif left is None or right is None:
            kind = "boundary_candidate"
        else:
            kind = "tangent_candidate"
        events.append({"kind": kind, "classification": "indeterminate",
                       "sample_interval_deg": [states[first].heel, states[last].heel],
                       "left_flank_deg": left.heel if left else None,
                       "right_flank_deg": right.heel if right else None,
                       "max_abs_sample_GZ_m": max(abs(s.gz) for _, s in group)})
    return {
        "sweep_bounds_deg": [states[0].heel, states[-1].heel],
        "near_zero_tolerance_m": tolerance, "crossing_angle_tolerance_deg": ANGLE_TOL_DEG,
        "coverage": [
            "Searches sign changes between sampled angles, including across a single near-zero sample.",
            "Multiple crossings between samples and unsampled tangencies may be missed.",
            "Near-zero boundary samples, same-sign contacts and consecutive near-zero samples are unresolved.",
            "The -180 and +180 degree endpoints describe the same orientation when both are present.",
        ],
        "events": events,
    }
