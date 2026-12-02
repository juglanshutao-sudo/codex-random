"""Verify the second layer from its proof and the separately supplied interval."""
from certificate import fields, rational, require, verify
from intervals import Interval


def verify_next(interval, doc):
    fields(doc, "format interval minimum result proof")
    require(doc["format"] == "rational-lantern/next-1" and doc["interval"] == str(interval),
            "second-layer certificate describes a different format or interval")
    verify(interval, doc["minimum"])
    primary = doc["minimum"]["result"]
    proof, result = doc["proof"], doc["result"]
    require(type(proof) is dict, "expected a second-layer proof")

    if interval.low == interval.high:
        fields(proof, "kind")
        require(proof["kind"] == "exhausted" and result is None, "a degenerate interval has no second layer")
        return

    fields(result, "denominator first last step")
    if primary["numerators"][0] != primary["numerators"][1]:
        fields(proof, "kind")
        require(proof["kind"] == "half-integers" and result["denominator"] == result["step"] == "2",
                "consecutive integers force denominator two and odd numerators")
        first, last = map(rational, (result["first"], result["last"]))
        require(first.denominator == last.denominator == 1 and first <= last and first % 2 == last % 2 == 1,
                "expected increasing odd numerators")
        lower_ok = (lambda x: x >= interval.low) if interval.left_closed else (lambda x: x > interval.low)
        upper_ok = (lambda x: x <= interval.high) if interval.right_closed else (lambda x: x < interval.high)
        require(lower_ok(first/2) and not lower_ok((first-2)/2)
                and upper_ok(last/2) and not upper_ok((last+2)/2),
                "half-integer range omits or includes candidates at an endpoint")
        return

    fields(proof, "kind left right")
    require(proof["kind"] == "split", "a unique minimum needs both open branches")
    pivot = rational(primary["witness"])
    verify(Interval(interval.low, pivot, interval.left_closed, False), proof["left"])
    verify(Interval(pivot, interval.high, False, interval.right_closed), proof["right"])

    leaders = []
    for side in ("left", "right"):
        branch = proof[side]["result"]
        if branch is not None:
            leader = rational(branch["witness"])
            require(leader.denominator > pivot.denominator, "branch did not exclude the complete first layer")
            leaders.append(leader)
    require(bool(leaders), "positive-width interval must have another rational")
    denominator = min(value.denominator for value in leaders)
    numerators = sorted(value.numerator for value in leaders if value.denominator == denominator)
    first, last = numerators[0], numerators[-1]
    require(result["denominator"] == str(denominator) and result["first"] == str(first)
            and result["last"] == str(last) and result["step"] == str(last-first or 1),
            "second layer must include exactly the minimum-denominator branch leaders")
