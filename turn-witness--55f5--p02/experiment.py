"""Reproduce TurnWitness's primary sign and timing experiments."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
import platform
import random
import statistics
import struct
import sys
import time

from turnwitness import METHODS, _evaluate


def decode(value):
    """Independent conversion from IEEE fields to an exact rational."""
    bits, = struct.unpack(">Q", struct.pack(">d", value))
    sign = -1 if bits >> 63 else 1
    biased = (bits >> 52) & 2047
    mantissa = bits & ((1 << 52) - 1)
    if biased:
        mantissa += 1 << 52
    exponent = max(1, biased) - 1023 - 52
    return Fraction(sign * (mantissa << max(0, exponent)), 1 << max(0, -exponent))


def oracle(coords):
    ax, ay, bx, by, cx, cy = map(decode, coords)
    area2 = ax*by + bx*cy + cx*ay - ay*bx - by*cx - cy*ax
    return (area2 > 0) - (area2 < 0)


def corpus(seed, count):
    rng = random.Random(seed)
    ordinary = [tuple(2*rng.random() - 1 for _ in range(6)) for _ in range(count)]
    near = []
    for i in range(count):
        n = rng.randrange(2**27, 2**28)
        b, c = (n, n+1), (n+1, n+2)
        if i % 2:
            b, c = c, b
        near.append(tuple(map(float, (0, 0, *b, *c))))
    tiny = [tuple(math.ldexp(rng.randint(-31, 31), -1074) for _ in range(6)) for _ in range(count)]
    result = {"ordinary": ordinary, "near-collinear": near, "subnormal": tiny}
    for exponent in (-600, -440, 440, 600):
        result[f"scale{exponent:+}"] = [tuple(math.ldexp(v, exponent) for v in row) for row in ordinary]
    return result


def timings(rows, repeats):
    samples = {m: [] for m in METHODS}
    for i in range(repeats + 1):
        pivot = i % len(METHODS)
        for method in METHODS[pivot:] + METHODS[:pivot]:
            start = time.perf_counter_ns()
            for row in rows:
                _evaluate(row, method)
            duration = time.perf_counter_ns() - start
            if i:  # Round zero warms all three branches.
                samples[method].append(duration / len(rows))
    return samples


def measure(rows, repeats):
    paths, signs = Counter(), Counter()
    mismatches = Counter(dict.fromkeys(METHODS, 0))
    indeterminate = Counter(dict.fromkeys(METHODS, 0))
    witness = None
    for index, row in enumerate(rows):
        reference = oracle(row)
        signs[reference] += 1
        decisions = {m: _evaluate(row, m) for m in METHODS}
        paths[decisions["filtered"].path] += 1
        for method, result in decisions.items():
            if result.sign is None:
                indeterminate[method] += 1
            elif result.sign != reference:
                mismatches[method] += 1
        if witness is None and any(r.sign != reference for r in decisions.values()):
            witness = {"index": index, "hex": [x.hex() for x in row], "oracle": reference,
                       "decisions": {m: r._asdict() for m, r in decisions.items()}}
    samples = timings(rows, repeats)
    return {"n": len(rows), "reference_signs": dict(signs), "filter_paths": dict(paths),
            "fallback_rate": 1 - paths["filter"]/len(rows), "finite_mismatches": dict(mismatches),
            "indeterminate": dict(indeterminate), "first_disagreement": witness,
            "ns_per_call_raw": samples, "ns_per_call_median": {m: statistics.median(v) for m, v in samples.items()}}


def run(seed, count, repeats):
    families = corpus(seed, count)
    digest = hashlib.sha256()
    results = {}
    for name, rows in families.items():
        digest.update(name.encode("ascii"))
        for row in rows:
            digest.update(struct.pack(">6d", *row))
        results[name] = measure(rows, repeats)
    ordinary = results["ordinary"]
    medians = ordinary["ns_per_call_median"]
    h1 = all(r["finite_mismatches"][m] + r["indeterminate"][m] == 0 for r in results.values() for m in ("exact", "filtered"))
    h1 &= all(results[name]["finite_mismatches"]["plain"] >= 1 for name in ("near-collinear", "subnormal"))
    h2 = ordinary["fallback_rate"] <= 0.05 and medians["filtered"] < medians["exact"]
    return {"generator_version": 1, "seed": seed, "cases_per_family": count, "timed_passes": repeats,
            "timing_scope": "validated six-float tuple through _evaluate, warm pass excluded",
            "platform": platform.platform(), "python": sys.version, "corpus_sha256": digest.hexdigest(),
            "families": results, "H1_supported_on_this_run": h1, "H2_supported_on_this_run": h2}


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=550502)
    parser.add_argument("--count", type=positive, default=512)
    parser.add_argument("--repeats", type=positive, default=7)
    args = parser.parse_args()
    print(json.dumps(run(args.seed, args.count, args.repeats), indent=2, sort_keys=True))
