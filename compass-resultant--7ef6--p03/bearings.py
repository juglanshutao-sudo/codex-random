"""Direction estimates in degrees, with an explicit selective reporting policy."""
from decimal import Decimal, localcontext
from functools import lru_cache
import math

UNITS = {'deg': 360.0, 'rad': math.tau}
ZERO_TOL = 16 * math.ulp(1.0)
CUTOFF_TOL = 16 * math.ulp(1.0)


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name} must be a finite number')
    try:
        valid = math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f'{name} must be a finite floating-point number')
    return float(value)


@lru_cache(maxsize=8)
def decimal_tau(precision):
    """Gauss–Legendre π; guard digits are supplied by the caller."""
    with localcontext() as ctx:
        ctx.prec = precision
        a, b, t, multiplier = Decimal(1), Decimal(1) / Decimal(2).sqrt(), Decimal('0.25'), 1
        for _ in range(precision.bit_length() + 1):
            midpoint = (a + b) / 2
            b = (a * b).sqrt()
            t -= multiplier * (a - midpoint) ** 2
            a = midpoint
            multiplier *= 2
        return (a + b) ** 2 / (2 * t)


def angle_deg(value, period, name):
    # JSON integers preserve their exact value. Reduce degrees before rounding.
    if type(value) is int and period == 360:
        return float(value % 360)
    if type(value) is int and value.bit_length() > 53:
        # Reduction by a binary64 2π would amplify its error once per turn.
        # Reduce large exact radian integers with sufficient decimal precision.
        digits = Decimal(value).adjusted() + 1
        with localcontext() as ctx:
            ctx.prec = digits + 45
            value = float(Decimal(value) % decimal_tau(ctx.prec))
    v = finite(value, name)
    if period == 360:
        return (v % 360) % 360
    # libm performs high-argument reduction for the actual binary64 input.
    return (math.degrees(math.atan2(math.sin(v), math.cos(v))) % 360) % 360


def error_deg(estimate, target):
    if estimate is None or target is None:
        return None
    return abs((estimate - target + 180) % 360 - 180)


def estimate(angles, unit, cutoff=.25, target=None):
    if not isinstance(unit, str) or unit not in UNITS:
        raise ValueError('unit must be "deg" or "rad"')
    if not isinstance(angles, list) or not angles:
        raise ValueError('angles must be a nonempty JSON array')
    cutoff = finite(cutoff, 'cutoff')
    if not 0 <= cutoff <= 1:
        raise ValueError('cutoff must be between 0 and 1')
    period = UNITS[unit]
    if target is not None:
        target = angle_deg(target, period, 'target')
    degrees = [angle_deg(x, period, f'angles[{i}]') for i, x in enumerate(angles)]
    radians = [math.radians(x) for x in degrees]
    n = len(radians)
    x = math.fsum(map(math.cos, radians)) / n
    y = math.fsum(map(math.sin, radians)) / n
    r = min(1.0, math.hypot(x, y))
    # For exactly repeated bearings the analytical resultant is one, even if
    # evaluating sin/cos and hypot loses a final bit.
    if all(a == degrees[0] for a in degrees):
        r = 1.0
    circular = None
    if r <= ZERO_TOL:
        reason = 'numerically_zero_resultant'
    else:
        circular = math.degrees(math.atan2(y, x)) % 360
        if circular == 360:  # modulo of a tiny negative value can round up
            circular = 0.0
        reason = 'below_cutoff' if cutoff - r > CUTOFF_TOL else 'reported'
    direction = circular if reason == 'reported' else None
    arithmetic = math.fsum(degrees) / n
    return {'n': n, 'target_deg': target, 'cutoff': cutoff, 'R': r, 'circular_variance': 1 - r,
            'decision': reason, 'reported_deg': direction, 'reported_error_deg': error_deg(direction, target),
            'arithmetic_deg': arithmetic, 'arithmetic_error_deg': error_deg(arithmetic, target),
            'circular_deg': circular, 'circular_error_deg': error_deg(circular, target)}
