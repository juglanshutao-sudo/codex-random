"""Orientation in a y-up Cartesian plane. Public API: orient(a, b, c)."""
import json
import math
import sys
from typing import NamedTuple

LOW, HIGH = 2.0**-450, 2.0**450
MARGIN = 2.0**-50  # 8 unit roundoffs, exact power of two
METHODS = ("plain", "exact", "filtered")


class Decision(NamedTuple):
    sign: int | None
    path: str


def _coordinate(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("coordinates must be binary64 numbers or decimal/hex strings")
    try:
        if isinstance(value, str) and value.strip().lower().lstrip("+-").startswith("0x"):
            result = float.fromhex(value)
        else:
            result = float(value)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"invalid binary64 coordinate: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError("coordinates must be finite")
    return result


def _points(a, b, c):
    values = []
    for point in (a, b, c):
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("each point must contain two coordinates")
        values.extend(_coordinate(value) for value in point)
    return tuple(values)


def _sign(value):
    return int(value > 0) - int(value < 0)


def _exact(coords):
    # The denominators are powers of two, so the largest is a common multiple.
    ratios = [value.as_integer_ratio() for value in coords]
    common = max(denominator for _, denominator in ratios)
    ax, ay, bx, by, cx, cy = (n * (common // d) for n, d in ratios)
    return _sign((bx - ax) * (cy - ay) - (by - ay) * (cx - ax))


def _evaluate(coords, method):
    if method == "exact":
        return Decision(_exact(coords), "integer")
    if method not in ("plain", "filtered", "normalized"):
        raise ValueError(f"unknown method {method!r}")

    ax, ay, bx, by, cx, cy = coords
    dx, dy, ex, ey = bx - ax, by - ay, cx - ax, cy - ay
    p, q = dx * ey, dy * ex
    det = p - q
    if method == "plain":
        if not math.isfinite(det):
            return Decision(None, "nonfinite")
        return Decision(_sign(det), "float")

    if any(d and (abs(d) < LOW or abs(d) > HIGH) for d in (dx, dy, ex, ey)):
        if method == "normalized":
            # In this window a shared power-of-two shift is exact for every
            # coordinate. The narrowest post-shift spacing is at least 2^-448.
            exponents = [math.frexp(value)[1] for value in coords if value]
            high = max(exponents)
            if high - min(exponents) <= 395:
                scaled = tuple(math.ldexp(value, -high) for value in coords)
                decision = _evaluate(scaled, "filtered")
                return Decision(decision.sign, "scaled-" + decision.path)
        return Decision(_exact(coords), "exact-range")
    if abs(det) > MARGIN * (abs(p) + abs(q)):
        return Decision(_sign(det), "filter")
    return Decision(_exact(coords), "exact-cancellation")


def orient(a, b, c, method="normalized"):
    """Return Decision(sign, path) on binary64 points. normalized adds exact rescaling."""
    return _evaluate(_points(a, b, c), method)


def main(args):
    usage = "usage: python3 turnwitness.py AX AY BX BY CX CY\nDecimals and C-style hexadecimal floats are accepted. Positive means counterclockwise (y up)."
    if args in (["-h"], ["--help"]):
        print(usage)
        return 0
    if len(args) != 6:
        print(usage, file=sys.stderr)
        return 2
    try:
        coords = _points(args[:2], args[2:4], args[4:])
        decisions = {m: _evaluate(coords, m)._asdict() for m in (*METHODS, "normalized")}
    except ValueError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"binary64_hex": [x.hex() for x in coords], **decisions}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
