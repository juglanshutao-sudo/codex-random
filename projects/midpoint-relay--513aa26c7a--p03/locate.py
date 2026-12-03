"""Locate the signed failing interval surrounding a given target midpoint."""
from fractions import Fraction

from geometry import midpoint_geometry, signed_interval
from rounding import read_tick, round_tick


def ieee_hex(tick, denominator, fraction_bits, bias, hex_digits):
    """Exact positive [1,2] bit pattern, or None when this format cannot hold it."""
    fraction, leftover = divmod((tick - denominator) << fraction_bits, denominator)
    if leftover:
        return None
    # At 2, fraction equals 1 << fraction_bits and carries into the exponent.
    return f"0x{(bias << fraction_bits) + fraction:0{hex_digits}x}"


def route(tick, grid_bits, q, p, mode):
    denominator = 1 << grid_bits
    middle = round_tick(tick, 1 << (grid_bits - q + 1), mode)
    target_step = 1 << (grid_bits - p + 1)
    direct = round_tick(tick, target_step, "nearest")
    final = round_tick(middle, target_step, "nearest")
    result = {"x": str(Fraction(tick, denominator)), "tick": tick,
              "middle": str(Fraction(middle, denominator)),
              "direct": str(Fraction(direct, denominator)), "via": str(Fraction(final, denominator)),
              "signed_ulp": (final - direct) // target_step}
    if (q, p) == (24, 11):
        result["ieee_hex"] = {
            "source_binary64": ieee_hex(tick, denominator, 52, 1023, 16),
            "middle_binary32": ieee_hex(middle, denominator, 23, 127, 8),
            "direct_binary16": ieee_hex(direct, denominator, 10, 15, 4),
            "via_binary16": ieee_hex(final, denominator, 10, 15, 4)}
    return result


def locate(grid_bits, q, p, mode, x=None, cell=None):
    denominator = 1 << grid_bits
    geometry = midpoint_geometry(grid_bits, q, p)
    step = denominator // geometry["midpoints"]
    if x is not None:
        tick = read_tick(x, denominator)
        cell = (tick - denominator) // step
    elif cell is None or not 0 <= cell < geometry["midpoints"]:
        raise ValueError(f"cell 须在 0…{geometry['midpoints'] - 1} 内")
    middle = denominator + cell * step + step // 2
    interval = signed_interval(cell, middle, geometry["width_per_midpoint"][mode])
    if x is None:
        # Reproducible input nearest the midpoint, whichever side is hazardous.
        tick = middle - interval[2] if interval else middle
    query = route(tick, grid_bits, q, p, mode)
    expected = 0
    failure = None
    if interval:
        first, last, delta = interval
        if first <= tick <= last:
            expected = delta
        failure = {"first_tick": first, "last_tick": last, "signed_ulp": delta,
                   "first_x": str(Fraction(first, denominator)),
                   "last_x": str(Fraction(last, denominator))}
    if expected != query["signed_ulp"]:
        raise ArithmeticError("单点舍入与解析区间判断不一致")
    return {"grid_bits": grid_bits, "q": q, "p": p, "mode": mode, "cell": cell,
            "midpoint_tick": middle, "midpoint": str(Fraction(middle, denominator)),
            "interval": failure, "inside_interval": expected != 0, "query": query}
