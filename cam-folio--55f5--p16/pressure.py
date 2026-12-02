"""Segmentwise pressure peaks and the pressure-only lower bound on base radius."""
import math

from motion import normalized


def shape(law, w):
    """Normalized displacement, rate, and log-rate slope on 0 < w <= 1/2."""
    z = math.pi*w
    if law == "harmonic":
        return math.sin(z/2)**2, math.pi*math.sin(z)/2, math.pi/math.tan(z)
    if law == "cycloidal":
        # z - sin(z) loses relative precision near zero.
        a = 2*z
        if a < .01:
            f = w * a*a * (1/6 - a*a*(1/120 - a*a/5040))
        else:
            f = w - math.sin(a)/math.tau
        return f, 2*math.sin(z)**2, math.tau/math.tan(z)
    f, g, _, _ = normalized(law,w)
    power = 2 if law == "345" else 3
    return f, g, power*(1-2*w)/(w*(1-w))


def bisect_positive_to_negative(residual):
    """Monotone sign crossing within the normalized low-lift half-stroke."""
    low, high = 0., .5
    for _ in range(64):
        mid = (low+high)/2
        if mid == low or mid == high:
            break
        if residual(mid) > 0:
            low = mid
        else:
            high = mid
    return (low+high)/2, (low,high)


def pressure_check(spec):
    per_segment = []
    sizing = []
    for index, seg in enumerate(spec.segments,1):
        if seg.law == "dwell":
            per_segment.append(dict(segment=index, law=seg.law, angle_deg=seg.start_deg,
                                    signed_pressure_deg=0., phase=0.,
                                    low_lift_phase_bracket=None))
            continue
        h = abs(seg.end_mm - seg.initial_mm)
        bottom = min(seg.initial_mm, seg.end_mm)
        prime = spec.base + spec.roller + bottom
        beta = math.radians(seg.span_deg)
        rise = seg.end_mm > seg.initial_mm

        def residual(w):
            f,g,log_slope = shape(seg.law,w)
            return log_slope*(prime+h*f) - h*g

        w, bracket = bisect_positive_to_negative(residual)
        f, g, _ = shape(seg.law,w)
        phi = math.degrees(math.atan2(h*g/beta,prime+h*f))
        phase = w if rise else 1-w
        per_segment.append(dict(segment=index, law=seg.law, phase=phase,
                                angle_deg=seg.start_deg+phase*seg.span_deg,
                                signed_pressure_deg=phi if rise else -phi,
                                low_lift_phase_bracket=bracket))
        if 0 < spec.limit < 90:
            scale = beta * math.tan(math.radians(spec.limit))
            # The support constraint Rb >= |s'|/tan(limit) - s - Rr.
            # Its maximum solves (log g)' = beta*tan(limit).
            u, _ = bisect_positive_to_negative(lambda x:shape(seg.law,x)[2] - scale)
            f, g, _ = shape(seg.law,u)
            # At subnormal angular limits the required radius can exceed binary64.
            required = math.inf if scale == 0 else h*g/scale - (bottom+h*f) - spec.roller
            actual_u = u if rise else 1-u
            sizing.append((required,index,seg.start_deg+seg.span_deg*actual_u))
    peak = max(per_segment,key=lambda row:abs(row["signed_pressure_deg"]))
    moving = any(seg.law != "dwell" for seg in spec.segments)
    if spec.limit == 0 and moving:
        sizing_result = dict(status="no_finite_radius_at_zero_limit", lower_bound_mm=None)
    elif not sizing:
        sizing_result = dict(status="no_positive_lower_bound", lower_bound_mm=0.)
    else:
        lower, index, angle = max(sizing, key=lambda record:record[0])
        if math.isfinite(lower):
            sizing_result = dict(status="finite",lower_bound_mm=max(0.,lower),
                                 witness_segment=index,witness_angle_deg=angle)
        else:
            sizing_result = dict(status="outside_numeric_range",lower_bound_mm=None)
    return dict(method="per-segment log-rate stationary equation, bracketed bisection",
                peak=peak, segments=per_segment, max_absolute_pressure_deg=abs(peak["signed_pressure_deg"]),
                pressure_limit_exceeded=abs(peak["signed_pressure_deg"]) > spec.limit,
                pressure_only_base_radius=sizing_result)
