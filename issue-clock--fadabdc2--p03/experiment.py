"""Regenerate the complete Issue Clock preregistered corpus and evidence."""
import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

from issue_clock import analyze
from machine import MIXED, POLICIES, UNIT
from oracle import exact
from replay import replay

FAMILIES = ("fork_join", "reduction", "random")
METRICS = ("makespan", "peak", "excess", "internal_stalls", "trailing_stalls")


def generate(family, seed, size):
    rng = random.Random(seed + 100000 * FAMILIES.index(family) + size * 1000)
    nodes = []

    def constant():
        nodes.append({"op": "const", "args": [], "value": rng.randint(-2**31, 2**31 - 1)})
        return len(nodes) - 1

    def operation(a, b):
        nodes.append({"op": rng.choice(("xor", "add", "mul")), "args": [a, b]})
        return len(nodes) - 1

    if family == "fork_join":
        root = constant()
        lanes = [root] * (2 if size == 8 else 4)
        for i in range(size - len(lanes)):
            lane = i % len(lanes)
            lanes[lane] = operation(lanes[lane], root)
        while len(lanes) > 1:
            right = lanes.pop()
            lanes[-1] = operation(lanes[-1], right)
    elif family == "reduction":
        leaves = [constant() for _ in range(size // 2)]
        while len(leaves) > 1:
            a = leaves.pop(rng.randrange(len(leaves)))
            b = leaves.pop(rng.randrange(len(leaves)))
            leaves.append(operation(a, b))
        operation(leaves[0], leaves[0])
    else:
        for i in range(size):
            if i < 2 or rng.random() < 0.18:
                constant()
            else:
                operation(rng.randrange(i), rng.randrange(i))
    # Source order is a single seeded topological listing shared by all policies.
    listing = []
    seen = {}
    while len(listing) < size:
        available = [i for i, item in enumerate(nodes) if i not in seen and all(p in seen for p in item["args"])]
        old = rng.choice(available)
        node = dict(nodes[old])
        node["args"] = [seen[p] for p in node["args"]]
        seen[old] = len(listing)
        listing.append(node)
    return listing


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    case_rows = []
    graphs = []
    references = []
    comparisons = []
    witness = None
    primary_counts = Counter()
    for n in (8, 24):
        for family in FAMILIES:
            for seed in range(30):
                graph = generate(family, seed, n)
                digest = hashlib.sha256(canonical(graph).encode()).hexdigest()
                graph_id = f"{family}.{n}.{seed}"
                graphs.append({"id": graph_id, "sha256": digest, "nodes": graph})
                for model, latency in (("unit", UNIT), ("mixed", MIXED)):
                    reference = exact(graph, latency) if n == 8 else None
                    if reference:
                        for point in reference["frontier"]:
                            actual = replay(graph, latency, point["trace"], 2)
                            assert (actual["makespan"], actual["peak"]) == (point["makespan"], point["peak"])
                        references.append({"id": graph_id, "model": model, **reference})
                    for budget in (2, 4):
                        report = analyze(graph, latency, budget)
                        for policy in POLICIES:
                            r = report["schedules"][policy]
                            assert r["makespan"] >= report["lower_bound"]
                            if model == "unit":
                                assert r["makespan"] == n
                            if reference:
                                assert any(p["makespan"] <= r["makespan"] and p["peak"] <= r["peak"]
                                           for p in reference["frontier"])
                            case_rows.append({"graph": graph_id, "model": model, "budget": budget, "policy": policy,
                                              **{k: r[k] for k in METRICS}, "lower_bound": report["lower_bound"]})
                        c = report["schedules"]["critical"]
                        p = report["schedules"]["pressure"]
                        dc, dp = p["makespan"] - c["makespan"], p["peak"] - c["peak"]
                        comparisons.append({"graph": graph_id, "model": model, "budget": budget,
                                            "cycles_delta": dc, "peak_delta": dp})
                        if (n, model, budget) == (8, "mixed", 2):
                            signs = tuple((v > 0) - (v < 0) for v in (dc, dp))
                            primary_counts[signs] += 1
                            if dp < 0 < dc and witness is None:
                                witness = {"id": graph_id, "sha256": digest, "nodes": graph,
                                           "case": report, "exact": reference}
    for filename, items in (("graphs.jsonl", graphs), ("frontiers.jsonl", references)):
        (out / filename).write_text("".join(canonical(i) + "\n" for i in items), encoding="utf-8")
    for filename, rows in (("measurements.csv", case_rows), ("paired.csv", comparisons)):
        with (out / filename).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    write_json(out / "witness.json", witness)
    summary = {"generator_version": 1, "experiment_version": 1, "graph_count": len(graphs),
               "policy_rows": len(case_rows), "paired_rows": len(comparisons), "exact_frontiers": len(references),
               "legal_orders_scored": sum(v["orders"] for v in references),
               "primary_graphs": sum(primary_counts.values()), "qualifying_cases": primary_counts[1, -1],
               "prediction": "supported" if witness else "refuted", "witness": witness["id"] if witness else None,
               "sign_table": [{"cycle_sign": a, "pressure_sign": b, "count": primary_counts[a, b]}
                              for a in (-1, 0, 1) for b in (-1, 0, 1)]}
    write_json(out / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    print(json.dumps(run(parser.parse_args().out), indent=2))
