"""Exact finite interval notation and shared wire format."""
import re
from dataclasses import dataclass
from fractions import Fraction

SCHEMA = "rational-lantern/1"
NUMBER = re.compile(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", re.ASCII)


def endpoint(token):
    token = token.strip()
    if not NUMBER.fullmatch(token):
        raise ValueError("expected a signed integer, decimal or fraction with a positive denominator")
    if any(len(digits) > 1000 for digits in re.findall(r"[0-9]+", token)) or (
        "." in token and sum(c.isdigit() for c in token) > 1000
    ):
        raise ValueError("endpoints support up to 1000 digits per integer component")
    try:
        value = Fraction(token)
        if max(len(str(abs(value.numerator))), len(str(value.denominator))) > 1000:
            raise ValueError("reduced endpoint components must fit 1000 decimal digits")
        return value
    except ZeroDivisionError as exc:
        raise ValueError("endpoint denominator must be positive") from exc


@dataclass(frozen=True)
class Interval:
    low: Fraction
    high: Fraction
    left_closed: bool
    right_closed: bool

    def __str__(self):
        return (("[" if self.left_closed else "(") + f"{self.low},{self.high}"
                + ("]" if self.right_closed else ")"))


def parse_interval(value):
    value = value.strip()
    if len(value) < 5 or value[0] not in "[(" or value[-1] not in "])" or value.count(",") != 1:
        raise ValueError("expected an interval such as '[0.15,0.35)'")
    lo, hi = map(endpoint, value[1:-1].split(","))
    if lo > hi:
        raise ValueError("the lower endpoint exceeds the upper endpoint")
    return Interval(lo, hi, value[0] == "[", value[-1] == "]")
