"""Frozen workloads, exhaustive comparison and repeatable experiment report."""
from collections import Counter
import hashlib
import json
import random

from joins import Metrics, PLANS, Row, oracle


def workload(kind: str, size: int, seed: int) -> tuple[list[Row], list[Row]]:
    randomizer = random.Random(seed)
    tables = []
    for side in ("L", "R"):
        rows = []
        for i in range(size):
            if kind == "sparse":
                start = 8 * i + randomizer.randrange(2)
                end = start + 3
            elif kind == "dense":
                start = -randomizer.randrange(1, size + 1)
                end = randomizer.randrange(1, size + 1)
            elif kind == "tails":
                start = randomizer.randrange(size * 4)
                end = size * 4 + 1 if i % 8 == 0 else start + randomizer.randint(1, 4)
            elif kind == "clusters":
                start = randomizer.randrange(8) * (size + 8) + randomizer.randrange(8)
                end = start + randomizer.randint(1, 8)
            else:
                raise ValueError(f"unknown workload {kind!r}")
            rows.append(Row(f"{side}{i}", start, end))
        randomizer.shuffle(rows)
        tables.append(rows)
    return tables[0], tables[1]


def compare(left: list[Row], right: list[Row], plans=PLANS) -> dict:
    reference = Counter(oracle(left, right))
    digest = hashlib.sha256()
    for pair, multiplicity in sorted(reference.items()):
        digest.update(json.dumps([list(pair), multiplicity], ensure_ascii=True).encode("ascii"))
        digest.update(b"\n")
    results = {}
    for name in plans:
        plan = PLANS[name]
        metrics = Metrics()
        observed = Counter(plan(left, right, metrics))
        if observed != reference:
            missing = next(iter(reference - observed), None)
            extra = next(iter(observed - reference), None)
            raise ValueError(f"{name} differs from oracle: missing {missing}, extra {extra}")
        results[name] = metrics.report(name)
    return {"left_rows": len(left), "right_rows": len(right), "matches": reference.total(),
            "oracle_sha256": digest.hexdigest(), "plans": results}


def run_study() -> dict:
    runs, verdicts = [], []
    for seed in (7, 19, 43):
        observations = {}
        for kind in ("sparse", "dense", "tails", "clusters"):
            result = compare(*workload(kind, 256, seed), plans=("index", "sweep"))
            observations[kind] = result
            runs.append({"distribution": kind, "seed": seed, **result})
        sparse = observations["sparse"]["plans"]
        dense = observations["dense"]["plans"]
        tails = observations["tails"]["plans"]
        verdicts.append({
            "seed": seed,
            "H1_sparse": sparse["index"]["candidate_pairs"] >= 64 * sparse["sweep"]["candidate_pairs"]
                         and sparse["sweep"]["peak_active"] <= 2,
            "H2_dense": dense["index"]["candidate_pairs"] == dense["sweep"]["candidate_pairs"] == 65536
                        and dense["sweep"]["peak_active"] == 512,
            "H3_tails": tails["sweep"]["peak_active"] >= 8 * sparse["sweep"]["peak_active"],
        })
    return {"schema": 1, "size_per_side": 256, "runs": runs, "hypotheses": verdicts}
