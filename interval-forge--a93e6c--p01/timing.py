"""Paired one-shot timings. See docs/v3-protocol.md for the frozen design."""
from collections import deque
from datetime import datetime, timezone
from itertools import permutations
from pathlib import Path
import hashlib
import platform
import random
import statistics
import sys
from time import perf_counter_ns

from experiments import compare
from joins import Metrics, PLANS, Row

SIZE = 384
WIDTHS = (2, 96, 1536)
SEEDS = (101, 307, 991)


def sampled_tables(width, seed):
    rng = random.Random(seed)
    tables = []
    for side in ("L", "R"):
        rows = []
        for i in range(SIZE):
            start = rng.randrange(16 * SIZE)
            rows.append(Row(f"{side}{i}", start, start + rng.randint(1, width)))
        tables.append(rows)
    return tables


def measure(plan, tables, expected):
    metrics = Metrics()
    start = perf_counter_ns()
    pairs = PLANS[plan](*tables, metrics)
    built = perf_counter_ns()
    # Consume every emitted Pair identically, without retaining the whole output.
    deque(pairs, maxlen=0)
    end = perf_counter_ns()
    if metrics.emitted_pairs != expected:
        raise ValueError(f"{plan} emitted {metrics.emitted_pairs}, expected {expected}")
    return {"plan": plan, "build_ns": built - start, "enumerate_ns": end - built,
            "total_ns": end - start}


def trial(width, seed):
    tables = sampled_tables(width, seed)
    verified = compare(*tables)
    for plan in PLANS:
        measure(plan, tables, verified["matches"])
    orders = list(permutations(PLANS))
    random.Random(seed * max(WIDTHS) + width).shuffle(orders)
    blocks = [[measure(plan, tables, verified["matches"]) for plan in order] for order in orders]
    return {"width": width, "seed": seed, **verified, "blocks": blocks}


def summarize(blocks):
    ratios = []
    totals = {name: [] for name in PLANS}
    for block in blocks:
        readings = {item["plan"]: item["total_ns"] for item in block}
        ratios.append(readings["forward"] / readings["sweep"])
        for name, duration in readings.items():
            totals[name].append(duration)
    q1, _, q3 = statistics.quantiles(ratios, n=4, method="inclusive")
    return {"paired_forward_over_sweep": {"min": min(ratios), "q1": q1,
             "median": statistics.median(ratios), "q3": q3, "max": max(ratios)},
            "median_total_ns": {p: statistics.median(times) for p, times in totals.items()}}


def verdicts(runs):
    ratios = {w: [r["summary"]["paired_forward_over_sweep"]["median"] for r in runs
                  if r["width"] == w] for w in WIDTHS}
    return {"E1_narrow_forward": all(x <= 0.90 for x in ratios[2]),
            "E2_wide_sweep": all(x >= 1 / 0.90 for x in ratios[1536])}


def benchmark():
    config = [(w, s) for w in WIDTHS for s in SEEDS]
    random.Random(713).shuffle(config)
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":", 1)[1].strip() for line in
                    Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    protocol = Path(__file__).resolve().parent / "docs" / "v3-protocol.md"
    start = datetime.now(timezone.utc).isoformat()
    runs = []
    for width, seed in config:
        observation = trial(width, seed)
        observation["summary"] = summarize(observation["blocks"])
        runs.append(observation)
    return {"schema": 1, "started_utc": start, "python": sys.version,
            "platform": platform.platform(), "cpu": cpu, "size_per_side": SIZE,
            "protocol_sha256": hashlib.sha256(protocol.read_bytes()).hexdigest(),
            "runs": runs, "hypotheses": verdicts(runs)}
