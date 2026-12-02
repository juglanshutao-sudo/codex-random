"""Verify a certificate against the caller's interval. Does not import the solver."""
import json
import re
from fractions import Fraction
from math import floor
from intervals import SCHEMA


def require(condition, message):
    if not condition:
        raise ValueError(message)


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate field {key!r}")
        result[key] = value
    return result


def read_document(stream):
    return json.load(stream, object_pairs_hook=no_duplicate_keys)


def fields(data, names):
    require(type(data) is dict and set(data) == set(names.split()), f"expected fields {names}")


def rational(value):
    require(isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,2002}(?:/[0-9]{1,2002})?", value),
            "certificate values must be finite integer or fraction strings")
    try:
        number = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("invalid certificate rational") from exc
    require(str(number) == value, "certificate rationals must be in reduced canonical form")
    return number


def verify(interval, doc):
    fields(doc, "format interval runs result proof")
    require(doc["format"] == SCHEMA, "unrecognized certificate format")
    require(doc["interval"] == str(interval), "certificate describes a different interval")
    proof, result, runs = doc["proof"], doc["result"], doc["runs"]
    require(type(proof) is dict and type(runs) is list, "invalid proof or runs")
    low, high = interval.low, interval.high

    def below(x):
        return x < low or (x == low and not interval.left_closed)

    def above(x):
        return x > high or (x == high and not interval.right_closed)

    if proof.get("kind") == "empty":
        fields(proof, "kind")
        require(result is None and not runs, "empty proof has a result or runs")
        require(low == high and (below(low) or above(high)), "interval contains rational points")
        return
    fields(result, "witness denominator numerators")
    answer = rational(result["witness"])
    require(not below(answer) and not above(answer), "witness is outside the interval")
    require(result["denominator"] == str(answer.denominator), "incorrect denominator")
    bounds = result["numerators"]
    require(type(bounds) is list and len(bounds) == 2, "expected inclusive numerator range")
    if proof.get("kind") == "integers":
        fields(proof, "kind")
        require(answer.denominator == 1 and not runs, "invalid integer proof")
        first, last = map(rational, bounds)
        require(first.denominator == last.denominator == 1 and first <= answer <= last,
                "invalid integer tie interval")
        require(not below(first) and below(first - 1) and not above(last) and above(last + 1),
                "incomplete integer tie range")
        require(answer == max(first, min(last, 0)), "witness must be the minimizer closest to zero")
        return

    fields(proof, "kind lower upper")
    require(proof["kind"] == "farey", "unknown certificate kind")
    left, right = rational(proof["lower"]), rational(proof["upper"])
    a, b = left.as_integer_ratio()
    c, d = right.as_integer_ratio()
    require(b*c - a*d == 1, "bounds must be adjacent with determinant one")
    require(below(left) and above(right), "interval must lie strictly between the bounds")
    require(answer.denominator == b + d and answer.numerator == a + c,
            "witness must attain the Farey lower bound")
    require(bounds == [str(a + c), str(a + c)], "mediant is the unique minimizer")

    # Replay via endpoint membership, without deriving the searcher's jump counts.
    a, b, c, d = floor(low), 1, floor(low) + 1, 1
    for move in runs:
        require(type(move) is list and len(move) == 2, "invalid run")
        side, count = move
        require(type(count) is str and re.fullmatch("[1-9][0-9]{0,2001}", count), "invalid run length")
        k = int(count)
        if side == "lower":
            a, b = a + k*c, b + k*d
            require(below(Fraction(a, b)) and not below(Fraction(a + c, b + d)),
                    "lower run crosses the interval or ends prematurely")
        elif side == "upper":
            c, d = c + k*a, d + k*b
            require(above(Fraction(c, d)) and not above(Fraction(a + c, b + d)),
                    "upper run crosses the interval or ends prematurely")
        else:
            raise ValueError("invalid run side")
    require(Fraction(a, b) == left and Fraction(c, d) == right, "trace ends at different bounds")
