"""Trace the N-th coefficient of a linearly recurrent sequence, with a second witness."""
import argparse
import json
import re
import sys
from pathlib import Path

from oracle import weights_at


def decimal_index(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        return int(value)
    raise ValueError("index must be a nonnegative decimal integer or digit string")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field: {key}")
        obj[key] = value
    return obj


def exact_input_integer(value):
    if isinstance(value, str) and re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value):
        return int(value)
    return value


def decimal_wire(value):
    """Represent every integer losslessly even in a binary64-only JSON reader."""
    if type(value) is int:
        return str(value)
    if isinstance(value, list):
        return [decimal_wire(item) for item in value]
    if isinstance(value, dict):
        return {name: decimal_wire(item) for name, item in value.items()}
    return value


def parse_case(source, override=None, *, exact=False):
    case = json.load(source, object_pairs_hook=unique_object)
    required = {"initial", "coefficients", "modulus", "index"}
    if not isinstance(case, dict) or set(case) != required:
        raise ValueError("provide exactly the fields initial, coefficients, modulus, index")
    initial, coefficients, modulus = case["initial"], case["coefficients"], case["modulus"]
    if exact:
        if isinstance(initial, list):
            initial = [exact_input_integer(value) for value in initial]
        if isinstance(coefficients, list):
            coefficients = [exact_input_integer(value) for value in coefficients]
        modulus = exact_input_integer(modulus)
    for key, values in (("initial", initial), ("coefficients", coefficients)):
        if not isinstance(values, list) or not values or any(type(v) is not int for v in values):
            raise ValueError(f"{key} must be a nonempty array of JSON integers")
    if len(initial) != len(coefficients):
        raise ValueError("initial and coefficients must have equal lengths")
    if type(modulus) is not int or modulus < 2:
        raise ValueError("modulus must be an integer >= 2")
    index = decimal_index(case["index"])
    return initial, coefficients, modulus, index if override is None else decimal_index(override)


def multiply(left, right, modulus):
    product = [0] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            product[i + j] += a * b
    return [value % modulus for value in product]


def lookup(initial, coefficients, modulus, index, trace=False):
    order = len(coefficients)
    initial = [v % modulus for v in initial]
    coefficients = [v % modulus for v in coefficients]
    q = [1] + [-v % modulus for v in coefficients]
    p = multiply(initial, q, modulus)[:order]
    answer = {
        "index": str(index), "order": order, "modulus": modulus, "initial": initial,
        "coefficients": coefficients, "start": {"p": p, "q": q}, "rounds": index.bit_length(),
    }
    if trace:
        answer["trace"] = []
    remaining = index
    while remaining:
        bit = remaining & 1
        mirror = [v if i % 2 == 0 else -v % modulus for i, v in enumerate(q)]
        numerator = multiply(p, mirror, modulus)
        denominator = multiply(q, mirror, modulus)
        if any(denominator[1::2]) or denominator[0] != 1:
            raise ArithmeticError("denominator parity or unit constant invariant failed")
        p, q = numerator[bit::2], denominator[::2]
        if trace:
            answer["trace"].append({
                "index": str(remaining), "bit": bit, "mirror_q": mirror,
                "numerator_product": numerator, "denominator_product": denominator,
                "odd_denominator_zero": True, "p": p, "q": q,
            })
        remaining >>= 1
    answer["terminal"] = {"p": p, "q": q}
    answer["value"] = p[0]
    weights = weights_at(coefficients, index, modulus)
    other_value = sum(w * a for w, a in zip(weights, initial)) % modulus
    if other_value != p[0]:
        raise ArithmeticError(f"independent witness disagrees: {other_value} versus {p[0]}")
    answer["verification"] = {"weights": weights, "value": other_value, "match": True}
    return answer


def display(result):
    print(f"a[{result['index']}] = {result['value']} (mod {result['modulus']})")
    print(f"order {result['order']} | {result['rounds']} halvings | coefficients in ascending powers")
    print(f"start   P={result['start']['p']}   Q={result['start']['q']}")
    for i, row in enumerate(result.get("trace", []), 1):
        parity = "odd" if row["bit"] else "even"
        print(f"\n{i:>3}. n={row['index']}  bit={row['bit']}  keep {parity} numerator")
        print(f"     Q(-x)={row['mirror_q']}")
        print(f"     P*Q(-x)={row['numerator_product']}")
        print(f"     Q*Q(-x)={row['denominator_product']}  [odd powers zero]")
        print(f"     next P={row['p']}   Q={row['q']}")
    print(f"\nn=0     P(0)={result['value']}   Q(0)=1")
    witness = result["verification"]
    print(f"check   x^N remainder={witness['weights']}")
    print(f"        dot {result['initial']} mod {result['modulus']} = {witness['value']}  MATCH")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="input JSON file, or - for standard input")
    parser.add_argument("--index", metavar="N", help="query another zero-based index")
    parser.add_argument("--trace", action="store_true", help="include every polynomial product and parity choice")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="write machine-readable JSON")
    output.add_argument("--exact-json", action="store_true",
                        help="accept decimal strings in the case; write every result integer as a decimal string")
    args = parser.parse_args()
    # This local CLI intentionally accepts full-size decimal integers in files/stdin.
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    try:
        if args.case == "-":
            case = parse_case(sys.stdin, args.index, exact=args.exact_json)
        else:
            with Path(args.case).open(encoding="utf-8") as source:
                case = parse_case(source, args.index, exact=args.exact_json)
        result = lookup(*case, trace=args.trace)
        if args.json or args.exact_json:
            payload = decimal_wire(result) if args.exact_json else result
            print(json.dumps(payload, separators=(",", ":")))
        else:
            display(result)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    except ArithmeticError as exc:
        parser.exit(1, f"verification error: {exc}\n")


if __name__ == "__main__":
    main()
