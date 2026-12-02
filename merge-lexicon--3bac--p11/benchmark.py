"""Check encode parity and measure the earlier rank-scan approach on fixed inputs."""
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
import time

from lexicon import PIECES, Span, replace_pair, train

ROOT = Path(__file__).resolve().parent


def rank_scan(model, data):
    result = []
    for match in PIECES.finditer(data):
        ids = list(match.group())
        for rank, rule in enumerate(model.rules):
            if len(ids) <= 1:
                break
            ids = replace_pair(ids, (rule.left, rule.right), 256 + rank)
        start = match.start()
        for token in ids:
            end = start + len(model.payload[token])
            result.append(Span(token, start, end))
            start = end
    return result


def measure(call):
    start = time.perf_counter()
    value = call()
    return value, time.perf_counter() - start


def run():
    rng = random.Random(60419)
    def terms(n):
        return b" ".join(bytes(rng.randrange(97, 123) for _ in range(rng.randrange(6, 18)))
                         for _ in range(n))
    mixed = (ROOT/"examples/train.txt").read_bytes()
    heldout = b"\n".join(json.loads(row)["text"].encode() for row in
                         (ROOT/"examples/heldout.jsonl").read_text(encoding="utf-8").splitlines())
    cases = [("harbor-heldout", mixed, 64, heldout * 40),
             ("synthetic-wide-vocab", terms(900), 512, terms(650)),
             ("identical-byte-run", b"a" * 4096, 12, b"a" * 4096)]
    rows = []
    for name, corpus, budget, data in cases:
        model = train([corpus], budget, min_count=1)
        timings = {"rank_scan": [], "ranked_neighbors": []}
        outputs = {}
        for trial in range(3):
            order = list(timings) if trial % 2 == 0 else list(reversed(timings))
            for method in order:
                call = model.encode if method == "ranked_neighbors" else lambda d: rank_scan(model, d)
                outputs[method], duration = measure(lambda: call(data))
                timings[method].append(round(duration, 7))
            if outputs["rank_scan"] != outputs["ranked_neighbors"]:
                raise RuntimeError(f"{name}: token ID or offset mismatch")
        rows.append({"case": name, "merges": len(model.rules), "bytes": len(data),
                     "input_sha256": hashlib.sha256(data).hexdigest(), "tokens": len(outputs["rank_scan"]),
                     "spans_equal": True, "seconds": timings, "median_ratio_scan_over_ranked_neighbors":
                     round(statistics.median(timings["rank_scan"])/statistics.median(timings["ranked_neighbors"]), 2)})
    print(json.dumps({"python": platform.python_version(), "results": rows}, indent=2))


if __name__ == "__main__":
    run()
