"""V0 bounded path-enumeration pilot, independent of the V1 DP."""
import itertools
import json
import math
import random
import statistics
from pathlib import Path


def run(model):
    p = model["probabilities"]
    k = model["threshold"]
    lo, hi = 0, 32
    for _ in range(64):
        mid = (lo + hi) / 2
        tilted = [a * math.exp(mid) / (1 - a + a * math.exp(mid)) for a in p]
        if sum(tilted) < k:
            lo = mid
        else:
            hi = mid
    records = {}
    for arm, theta in [("plain", 0), ("matched", (lo + hi) / 2)]:
        q = [a * math.exp(theta) / (1 - a + a * math.exp(theta)) for a in p]
        tail, moment2 = 0, 0
        for bits in itertools.product((0, 1), repeat=len(p)):
            if sum(bits) < k:
                continue
            target = math.prod(a if b else 1 - a for a, b in zip(p, bits))
            prop = math.prod(a if b else 1 - a for a, b in zip(q, bits))
            tail += target
            moment2 += target ** 2 / prop
        samples = []
        for seed in range(model["seed"], model["seed"] + model["repeats"]):
            rng = random.Random(seed)
            total = 0
            for _ in range(model["budget"]):
                bits = [rng.random() < a for a in q]
                if sum(bits) >= k:
                    total += math.prod((a / c if b else (1-a)/(1-c))
                                       for a, c, b in zip(p, q, bits))
            samples.append(total / model["budget"])
        records[arm] = dict(exact_tail=tail, theta=theta, raw=samples,
                            zero_batches=samples.count(0), mean=statistics.mean(samples),
                            rse=math.sqrt((moment2/tail**2 - 1) / model["budget"]))
    ratio = records["matched"]["rse"] / records["plain"]["rse"]
    assert 1e-8 <= tail <= 1e-3 and ratio <= 0.25
    return dict(arms=records, rse_ratio=ratio, decision="proceed to three spectra")


if __name__ == "__main__":
    model = json.loads(Path(__file__).with_name("fixtures").joinpath("pilot.json").read_text())
    print(json.dumps(run(model), indent=2))
