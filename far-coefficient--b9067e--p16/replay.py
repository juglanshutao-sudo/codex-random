"""Recheck a saved --trace JSON report against its external recurrence and target index."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import sys

from far import parse_case, unique_object
from oracle import weights_at


class Mismatch(ValueError):
    """A well-formed JSON report failed a local replay check."""


def require(actual, expected, path, exact):
    """Compare a report field using its original wire types, including booleans."""
    if type(expected) is list:
        if type(actual) is not list or len(actual) != len(expected):
            raise Mismatch(f"{path}: expected an array of length {len(expected)}")
        for i, (got, want) in enumerate(zip(actual, expected)):
            require(got, want, f"{path}[{i}]", exact)
    elif type(expected) is dict:
        if type(actual) is not dict:
            raise Mismatch(f"{path}: expected an object")
        for key, value in expected.items():
            if key not in actual:
                raise Mismatch(f"{path}.{key}: missing field")
            require(actual[key], value, f"{path}.{key}", exact)
        for key in actual.keys() - expected.keys():
            raise Mismatch(f"{path}.{key}: unexpected field")
    else:
        if exact and type(expected) is int:
            expected = str(expected)
        if type(actual) is not type(expected) or actual != expected:
            raise Mismatch(f"{path}: expected {expected!r}, got {actual!r}")


def product_by_degree(left, right, modulus):
    """Compute each coefficient by its degree; independent of the writer's multiply."""
    result = []
    for power in range(len(left) + len(right) - 1):
        first = max(0, power - len(right) + 1)
        last = min(power, len(left) - 1)
        result.append(sum(left[i] * right[power - i] for i in range(first, last + 1)) % modulus)
    return result


def replay(case, report):
    if not isinstance(report, dict):
        raise Mismatch("report: expected an object")
    initial, coefficients, modulus, index = case
    initial = [v % modulus for v in initial]
    coefficients = [v % modulus for v in coefficients]
    d = len(coefficients)
    rounds = index.bit_length()
    exact = type(report.get("order")) is str
    q = [1] + [-v % modulus for v in coefficients]
    p = product_by_degree(initial, q, modulus)[:d]
    header = {"index": str(index), "order": d, "modulus": modulus, "initial": initial,
              "coefficients": coefficients, "start": {"p": p, "q": q}, "rounds": rounds}
    tail_keys = {"trace", "terminal", "value", "verification"}
    require({k: v for k, v in report.items() if k not in tail_keys}, header, "report", exact)
    if "trace" not in report:
        raise Mismatch("report.trace: missing trace; generate the report with --trace")
    steps = report["trace"]
    if not isinstance(steps, list) or len(steps) != rounds:
        raise Mismatch(f"report.trace: expected {rounds} rounds")
    remaining = index
    for number, saved in enumerate(steps, 1):
        bit = remaining % 2
        mirror = [v * (-1 if i % 2 else 1) % modulus for i, v in enumerate(q)]
        numerator = product_by_degree(p, mirror, modulus)
        denominator = product_by_degree(q, mirror, modulus)
        if any(denominator[1::2]) or denominator[0] != 1:
            raise ArithmeticError(f"round {number}: recomputed denominator violates parity or unit constant")
        p, q = numerator[bit::2], denominator[::2]
        require(saved, {
            "index": str(remaining), "bit": bit, "mirror_q": mirror,
            "numerator_product": numerator, "denominator_product": denominator,
            "odd_denominator_zero": True, "p": p, "q": q,
        }, f"round {number}", exact)
        remaining //= 2
    weights = weights_at(coefficients, index, modulus)
    witness = sum(w * a for w, a in zip(weights, initial)) % modulus
    if witness != p[0]:
        raise ArithmeticError("recomputed terminal scalar disagrees with characteristic remainder")
    require({k: report[k] for k in tail_keys - {"trace"} if k in report}, {
        "terminal": {"p": p, "q": q}, "value": p[0],
        "verification": {"weights": weights, "value": witness, "match": True},
    }, "report", exact)
    return rounds, witness


def open_input(name):
    return nullcontext(sys.stdin) if name == "-" else Path(name).open(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="original input JSON")
    parser.add_argument("report", help="saved --trace --json or --trace --exact-json output")
    parser.add_argument("--index", metavar="N", help="same override used to generate the report")
    args = parser.parse_args()
    if args.case == args.report == "-":
        parser.error("only one of case and report can use standard input")
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    try:
        with open_input(args.case) as source:
            case = parse_case(source, args.index, exact=True)
        with open_input(args.report) as source:
            report = json.load(source, object_pairs_hook=unique_object)
        rounds, value = replay(case, report)
        print(f"PASS: {rounds} rounds; a[{case[3]}] = {value} (mod {case[2]})")
    except (Mismatch, ArithmeticError) as error:
        parser.exit(1, f"replay failed: {error}\n")
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"input error: {error}\n")


if __name__ == "__main__":
    main()
