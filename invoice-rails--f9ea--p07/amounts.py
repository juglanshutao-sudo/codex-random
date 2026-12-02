"""Exact rational arithmetic for XML decimal values, with one cent-rounding policy."""
import re
from fractions import Fraction

DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


def number(text):
    if len(text) > 64 or not DECIMAL.fullmatch(text):
        raise ValueError("expected an XML decimal of at most 64 characters")
    return Fraction(text)


def cents(value):
    value = Fraction(value)
    n = (abs(value) * 100 + Fraction(1, 2)).__floor__()
    return Fraction(n if value >= 0 else -n, 100)


def show(value):
    """Render terminating fractions exactly, including large values."""
    value = Fraction(value)
    sign = "-" if value < 0 else ""
    numerator, divisor = abs(value).as_integer_ratio()
    integer, remainder = divmod(numerator, divisor)
    digits = []
    while remainder and len(digits) < 130:
        digit, remainder = divmod(remainder * 10, divisor)
        digits.append(str(digit))
    if remainder:
        return str(value)
    return sign + str(integer) + ("." + "".join(digits) if digits else "")
