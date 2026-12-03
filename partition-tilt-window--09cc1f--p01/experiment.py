"""Pre-registered CPU-time blocks. Each CSV row is one measured method and batch."""
import argparse
import csv
import json
import math
import platform
import random
import sys
import time
from fractions import Fraction
from pathlib import Path

from partitions import counts, whole_count
from sampler import CountedRandom, Sampler, retained_size

BLOCKS = 6
METHODS = [("whole", 0), ("window", 1), ("window", 2), ("window", 4), ("window", 8), ("dp", 0)]
FIELDS = ("n", "tilt", "q", "batch", "block", "position", "seed", "method", "k",
          "build_ns", "sample_ns", "total_ns", "attempts", "accepted", "overshoot", "weight_reject",
          "bits", "retained_bytes", "theory_p")


def cells(study='v1'):
    for n in (32, 64, 128, 256):
        for ti, (tilt, c) in enumerate((("cold", 1.15), ("central", 1.0), ("warm", 0.85))):
            q = Fraction(round(1000 * math.exp(-c * math.pi / math.sqrt(6 * n))), 1000)
            batches = [1, 32, 512] if (n, tilt) == (128, "central") else [1, 32]
            if study == "large-batch":
                batches = [512]
            for batch in batches:
                yield n, ti, tilt, q, batch


def schedule(n, ti, batch, block):
    seed = 910200000 + 100000 * n + 10000 * ti + batch * 10 + block
    methods = METHODS.copy()
    random.Random(seed + 70000000).shuffle(methods)
    return seed, methods


def theory(n, k, q):
    logq = math.log(float(q))
    ck = counts(n, k)[-1]
    logw = max(math.log(v) + r * logq for r, v in enumerate(ck) if v)
    logp = math.log(whole_count(n)) + n * logq - logw
    return math.exp(logp + sum(math.log1p(-math.exp(j * logq)) for j in range(k + 1, n + 1)))


def measure(output, study='v1'):
    output.mkdir(parents=True, exist_ok=True)
    with (output / "raw.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for n, ti, tilt, q, batch in cells(study):
            rates = {k: theory(n, k, q) for _, k in METHODS}
            for block in range(BLOCKS):
                seed, methods = schedule(n, ti, batch, block)
                for pos, (method, k) in enumerate(methods):
                    rng = CountedRandom(seed)
                    start = time.process_time_ns()
                    engine = Sampler(n, k, q, method, "float")
                    ready = time.process_time_ns()
                    result = engine.draw(rng, batch, keep=False)
                    end = time.process_time_ns()
                    writer.writerow([n, tilt, str(q), batch, block, pos, seed, method, engine.k,
                                     ready-start, end-ready, end-start, result["attempts"], result["accepted"],
                                     result["rejected"]["overshoot"], result["rejected"]["weight"],
                                     rng.bits, retained_size(engine), 1 if method == "dp" else rates[k]])
                    del engine
                f.flush()
    (output / "environment.json").write_text(json.dumps({
        "python": sys.version, "platform": platform.platform(), "clock": str(time.get_clock_info("process_time")),
        "blocks": BLOCKS, "mode": "float", "process": "single", "requested_bits": "53 per random, k per getrandbits(k)"
    }, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--study", choices=["v1", "large-batch"], default="v1")
    args = p.parse_args()
    measure(args.output, args.study)
