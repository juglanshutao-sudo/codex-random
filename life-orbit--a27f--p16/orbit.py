"""Classify or verify a finite Conway Life seed."""
import argparse
import hashlib
import json
import sys

from engine import classify, evolve
from rle import FILE_BYTES, bounded_read, decode

DEFAULTS = {"generations": 512, "cells": 4096, "history": 100_000}
MAXIMUM = {"generations": 100_000, "cells": 20_000, "history": 1_000_000}
REPORT_BYTES = 4_194_304


def valid_limits(limits):
    if not isinstance(limits, dict) or set(limits) != set(DEFAULTS):
        raise ValueError("invalid budget fields")
    for key, value in limits.items():
        if type(value) is not int or not 0 <= value <= MAXIMUM[key]:
            raise ValueError(f"{key} must be an integer between 0 and {MAXIMUM[key]}")


def report(data, limits):
    valid_limits(limits)
    seed = decode(data, limits["cells"])
    return {"format": "life-orbit/1", "rule": "B3/S23", "limits": limits,
            "input_sha256": hashlib.sha256(data).hexdigest(), "result": classify(seed, limits)}


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key}")
        result[key] = value
    return result


def verify(data, document):
    if not isinstance(document, dict):
        raise ValueError("expected a JSON object")
    if document.get("format") != "life-orbit/1" or document.get("rule") != "B3/S23":
        raise ValueError("unsupported certificate format or rule")
    if document.get("input_sha256") != hashlib.sha256(data).hexdigest():
        raise ValueError("certificate input digest differs from supplied RLE")
    limits = document.get("limits")
    expected = report(data, limits)
    if canonical_json(document) != canonical_json(expected):
        raise ValueError("certificate differs from replay of the supplied RLE")
    return expected["result"]


def sample_verified(data, document, result, generation):
    """Sample a proven orbit in time independent of the target's cycle count."""
    if not 0 <= generation <= 10**18:
        raise ValueError("sample generation must be between 0 and 10^18")
    if result["classification"] == "unknown":
        raise ValueError("sampling requires a recurrence or extinction certificate")
    dx = dy = 0
    if result["classification"] == "extinct" and generation >= result["generation"]:
        cells, steps = set(), 0
    elif "period" in result and generation >= result["first_generation"]:
        cycles, steps = divmod(generation - result["first_generation"], result["period"])
        dx, dy = (amount * cycles for amount in result["displacement"])
        cells = {tuple(point) for point in result["first_cells"]}
    else:
        cells = decode(data, document["limits"]["cells"]).cells
        steps = generation
    for _ in range(steps):
        cells = evolve(cells)
    return {"input_sha256": document["input_sha256"], "generation": generation,
            "cells": sorted([x + dx, y + dy] for x, y in cells)}


def summary(result):
    which = result["classification"]
    base = f"{which}  generation={result['generation']}  population={result['population']}"
    if "reason" in result:
        return f"{base}  limit={result['reason']}"
    if "period" in result:
        dx, dy = result["displacement"]
        return f"{base}  first={result['first_generation']}  period={result['period']}  drift=({dx:+d},{dy:+d})"
    return base


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    analyze = sub.add_parser("classify", help="find earliest recurrence, extinction or budget stop")
    analyze.add_argument("rle")
    for key, default in DEFAULTS.items():
        analyze.add_argument("--" + key, type=int, default=default,
                             help=f"inclusive budget, default {default}, maximum {MAXIMUM[key]}")
    analyze.add_argument("--json", action="store_true", help="write a replay certificate to stdout")
    check = sub.add_parser("verify", help="recompute and compare the complete certificate")
    check.add_argument("rle")
    check.add_argument("certificate")
    sample = sub.add_parser("sample", help="verify a certificate and emit absolute live cells at a target generation")
    sample.add_argument("rle")
    sample.add_argument("certificate")
    sample.add_argument("generation", type=int)
    args = parser.parse_args(argv)
    try:
        data = bounded_read(args.rle, FILE_BYTES)
        if args.action == "classify":
            output = report(data, {key: getattr(args, key) for key in DEFAULTS})
            print(canonical_json(output) if args.json else summary(output["result"]))
        else:
            raw = bounded_read(args.certificate, REPORT_BYTES)
            document = json.loads(raw, object_pairs_hook=unique)
            result = verify(data, document)
            if args.action == "sample":
                print(canonical_json(sample_verified(data, document, result, args.generation)))
            else:
                print("verified  " + summary(result))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"life-orbit: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
