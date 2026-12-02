"""Paired test of the secondary normalizing filter on fixed and adversarial inputs."""
from collections import Counter
import hashlib
import itertools
import json
import math
import platform
import random
import statistics
import struct
import sys
import time

from experiment import corpus, oracle
from turnwitness import _evaluate


ARMS = ("filtered", "normalized")


def bench(rows):
    samples = {method: [] for method in ARMS}
    for i in range(10):
        for method in ARMS[::1 if i % 2 == 0 else -1]:
            start = time.perf_counter_ns()
            for row in rows:
                _evaluate(row, method)
            elapsed = time.perf_counter_ns() - start
            if i:
                samples[method].append(elapsed / len(rows))
    return samples


def compare(rows):
    paths = {m: Counter() for m in ARMS}
    mismatch = Counter(dict.fromkeys(ARMS, 0))
    first_error = None
    for row in rows:
        truth = oracle(row)
        for method in ARMS:
            decision = _evaluate(row, method)
            paths[method][decision.path] += 1
            if decision.sign != truth:
                mismatch[method] += 1
                if first_error is None:
                    first_error = dict(hex=[x.hex() for x in row], oracle=truth, method=method,
                                       decision=decision._asdict())
    return {"n": len(rows), "paths": paths, "oracle_mismatches": mismatch,
            "exact_calls": {m: sum(n for k, n in counts.items() if "exact-" in k) for m, counts in paths.items()},
            "first_error": first_error}


def supplementary():
    rng = random.Random(550503)

    def random_float():
        while True:
            value, = struct.unpack(">d", rng.getrandbits(64).to_bytes(8, "big"))
            if math.isfinite(value):
                return value

    def permutations(row):
        points = (row[:2], row[2:4], row[4:])
        return [tuple(itertools.chain.from_iterable(p)) for p in itertools.permutations(points)]

    result = {"bit-pattern-permutations": [], "duplicate-permutations": [], "shifted-unit-permutations": []}
    for i in range(256):
        row = tuple(random_float() for _ in range(6))
        result["bit-pattern-permutations"].extend(permutations(row))
        result["duplicate-permutations"].extend(permutations((*row[:4], *row[2:4])))
        exponent = (-1000, -600, -451, 451, 600, 980)[i % 6]
        n = rng.randrange(2**27, 2**28)
        unit = tuple(math.ldexp(x, exponent) for x in (0, 0, n, n+1, n+1, n+2))
        result["shifted-unit-permutations"].extend(permutations(unit))
    return result


def run():
    primary, digest = {}, hashlib.sha256()
    for name, rows in corpus(550502, 512).items():
        digest.update(name.encode("ascii"))
        for row in rows:
            digest.update(struct.pack(">6d", *row))
        record = compare(rows)
        samples = bench(rows)
        record.update(ns_per_call_raw=samples, ns_per_call_median={m: statistics.median(v) for m, v in samples.items()})
        primary[name] = record
    stress = {name: compare(rows) for name, rows in supplementary().items()}
    # A global shift based on the largest absolute value erases positive area.
    maximum, tiny = 2.0**1023, math.ulp(0.0)
    mixed = (0.0, 0.0, maximum, 0.0, maximum, tiny)
    unsafe_scaled = tuple(math.ldexp(x, -1024) for x in mixed)
    counterexample = {
        "original_hex": [x.hex() for x in mixed], "unsafe_scaled_hex": [x.hex() for x in unsafe_scaled],
        "oracle_original": oracle(mixed), "oracle_unsafe_scaled": oracle(unsafe_scaled),
        "normalized": _evaluate(mixed, "normalized")._asdict(),
    }
    supported = all(r["oracle_mismatches"]["normalized"] == 0 for r in (*primary.values(), *stress.values()))
    supported &= all(primary[k]["exact_calls"]["normalized"] < primary[k]["exact_calls"]["filtered"]
                     for k in ("scale-600", "scale+600"))
    return {"platform": platform.platform(), "python": sys.version, "primary_seed": 550502,
            "corpus_sha256": digest.hexdigest(), "primary": primary, "secondary_seed": 550503,
            "timing_scope": "same validated tuples, one warm-up pass then nine alternating-order timed passes",
            "stress": stress, "unsafe_scaling_counterexample": counterexample,
            "scaling_criterion_supported_on_this_run": supported}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
