"""Independent reduced-denominator scan and regressions for the second layer."""
from copy import deepcopy
from fractions import Fraction
from itertools import combinations_with_replacement, product
from math import ceil, floor, gcd

from intervals import Interval, parse_interval
from next_certificate import verify_next
from next_layer import next_layer


def enumerate_layers(interval, ceiling):
    """Enumerate all reduced p/q with increasing q until two distinct layers exist."""
    if interval.low == interval.high:
        return None
    first_seen = False
    for q in range(1, ceiling + 1):
        winners = []
        for p in range(floor(q * interval.low), ceil(q * interval.high) + 1):
            if gcd(p, q) != 1:
                continue
            x = Fraction(p, q)
            if x < interval.low or x > interval.high:
                continue
            if (x == interval.low and not interval.left_closed) or (x == interval.high and not interval.right_closed):
                continue
            winners.append(p)
        if winners:
            if first_seen:
                return q, winners
            first_seen = True
    raise AssertionError(f"oracle ceiling {ceiling} reached for {interval}")


def compare(interval, ceiling):
    doc = next_layer(interval)
    verify_next(interval, doc)
    result = doc["result"]
    actual = None
    if result is not None:
        low, high, step = map(int, (result["first"], result["last"], result["step"]))
        actual = int(result["denominator"]), list(range(low, high + 1, step))
    expected = enumerate_layers(interval, ceiling)
    if actual != expected:
        raise AssertionError((interval, actual, expected))
    return doc


def checked(interval):
    doc = next_layer(interval)
    verify_next(interval, doc)
    return doc


def exercise():
    endpoints = sorted({Fraction(p, q) for q in range(1, 8) for p in range(-2*q, 2*q+1)})
    count = 0
    for lo, hi in combinations_with_replacement(endpoints, 2):
        for lc, rc in product((False, True), repeat=2):
            compare(Interval(lo, hi, lc, rc), 256)
            count += 1
    print(f"Second distinct layer: exhaustive reduced numerator scan matched all {count} signed windows.")

    pi = compare(parse_interval("[3.1415925,3.1415935)"), 15375)
    assert pi["result"]["denominator"] == "15375" and pi["result"]["first"] == pi["result"]["last"] == "48302"
    print("Rounded π: scanned q=1..15375; first 355/113, second 48302/15375, both unique.")

    n = 10**1000 - 1
    for raw, sign in [(f"(0,1/{n})", 1), (f"(-1/{n},0)", -1)]:
        doc = checked(parse_interval(raw))
        assert doc["result"] == {"denominator":str(n+2), "first":str(sign), "last":str(sign), "step":"1"}
    wide = checked(parse_interval(f"[-{n},{n}]"))["result"]
    assert wide == {"denominator":"2","first":str(1-2*n),"last":str(2*n-1),"step":"2"}
    print("1,000-digit endpoints: reflected narrow intervals returned q=N+2; wide integer ties used one odd range.")

    a, b = 1, 1
    for _ in range(1250):
        a, b = b, a + b
    lo, hi = sorted((Fraction(a,b), Fraction(b,a+b)))
    doc = checked(Interval(lo, hi, False, False))
    pivot = Fraction(a+b, a+2*b)
    expected = Fraction(pivot.numerator+a, pivot.denominator+b)
    assert doc["result"]["denominator"] == str(expected.denominator)
    assert doc["result"]["first"] == doc["result"]["last"] == str(expected.numerator)
    print("Deep adjacent Fibonacci interval: both certified branches replayed; smaller child is the next layer.")

    failures = 0
    def reject(interval, doc):
        nonlocal failures
        try:
            verify_next(interval, doc)
        except ValueError:
            failures += 1
            return
        raise AssertionError("accepted a changed second-layer certificate")

    symmetric = parse_interval("(0,1)")
    base = next_layer(symmetric)
    for key, value in [("first", "2"), ("last","3"), ("step","2"), ("denominator","2")]:
        doc = deepcopy(base)
        doc["result"][key] = value
        reject(symmetric, doc)
    doc = deepcopy(base)
    doc["proof"]["left"] = doc["proof"]["right"]
    reject(symmetric, doc)
    doc = deepcopy(base)
    doc["minimum"]["runs"] = [["upper", "1"]]
    reject(symmetric, doc)
    doc = deepcopy(base)
    doc["proof"]["right"]["interval"] = "[1/2,1)"
    reject(symmetric, doc)
    for first, last in [("-1", "3"), ("-5","3"), ("-3","2")]:
        window = parse_interval("[-2,2]")
        doc = next_layer(window)
        doc["result"].update(first=first, last=last)
        reject(window, doc)
    window = parse_interval("[1/2,1/2]")
    doc = next_layer(window)
    doc["result"] = base["result"]
    reject(window, doc)
    print(f"Second-layer verifier rejected {failures} mutations of bounds, completeness, split and exhaustion.")
