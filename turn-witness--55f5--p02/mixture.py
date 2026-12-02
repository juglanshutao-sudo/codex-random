"""Follow-up on the reviewer's estimated crossover using actual mixed sequences."""
import json
import platform
import random
import statistics
import sys

from experiment import corpus, oracle, timings
from turnwitness import _evaluate


def run():
    seed, count, repeats = 550502, 512, 11
    families = corpus(seed, count)
    rng = random.Random(seed + 1)
    results = []
    for difficult in (0, 128, 256, 320, 384, 448, 512):
        rows = families["ordinary"][:count - difficult] + families["near-collinear"][:difficult]
        for ordering in ("blocked", "shuffled"):
            if ordering == "shuffled":
                rng.shuffle(rows)
            expected = [oracle(row) for row in rows]
            decisions = [_evaluate(row, "filtered") for row in rows]
            samples = timings(rows, repeats)
            median = {m: statistics.median(v) for m, v in samples.items()}
            results.append({
                "order": ordering, "near_n": difficult, "n": count,
                "observed_fallbacks": sum(r.path.startswith("exact-") for r in decisions),
                "filtered_sign_mismatches": sum(r.sign != truth for r, truth in zip(decisions, expected)),
                "ns_per_call_raw": samples, "ns_per_call_median": median,
                "filtered_over_exact": median["filtered"] / median["exact"],
            })
    return {"seed": seed, "timed_passes": repeats, "python": sys.version,
            "platform": platform.platform(), "observations": results,
            "timing_scope": "warm validated binary64 tuples, V1 filtered versus exact, no parsing or oracle"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
