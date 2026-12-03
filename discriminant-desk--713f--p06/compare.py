"""Reproduce V1/V3 full ordered output checks and local timing."""
from hashlib import sha256
import json
from math import gcd, isqrt
import platform
from statistics import median
from time import perf_counter

from forms import classes


def v1_scan(d):
    found = []
    for a in range(1, isqrt(-d // 3) + 1):
        start = 1 - a
        for b in range(start + (d - start) % 2, a + 1, 2):
            c, rem = divmod(b * b - d, 4 * a)
            if rem == 0 and c >= a and (a != c or b >= 0) and gcd(a, b, c) == 1:
                found.append((a, b, c))
    return found


def compare(d):
    timings = {"v1": [], "current": []}
    runs = [("v1", v1_scan), ("current", classes)]
    for repeat in range(5):
        results = {}
        for name, func in runs[::1 if repeat % 2 == 0 else -1]:
            start = perf_counter()
            result = func(d)
            timings[name].append((perf_counter() - start) * 1000)
            results[name] = result
        if results["v1"] != results["current"]:
            raise ValueError(f"有序代表不一致 D={d}")
    encoded = json.dumps(result, separators=(",", ":")).encode()
    old, new = map(median, (timings["v1"], timings["current"]))
    return dict(D=d, class_number=len(result), ordered_sha256=sha256(encoded).hexdigest(),
                v1_median_ms=round(old, 4), current_median_ms=round(new, 4),
                ratio=round(old/new, 2), raw_ms={k: [round(x, 4) for x in v] for k, v in timings.items()})


if __name__ == "__main__":
    print(json.dumps(dict(python=platform.python_version(), machine=platform.machine(),
                          platform=platform.system(), trials=5, units="ms")))
    for d in (-23, -10007, -100003, -1000003, -10000000, -10000003):
        print(json.dumps(compare(d)))
