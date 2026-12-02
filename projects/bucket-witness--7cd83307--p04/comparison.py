"""Compare bounded relocation strategies on shared prefixes and order permutations."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import random
from statistics import median

from model import augment, check_online, derived_seed, inspect, instance, kick_walk, matching
from study import bootstrap, graph, write_csv, write_json


def paired_comparison(out):
    rows = []
    for trial in range(128):
        graph_seed = derived_seed(47017, trial, "graph")
        walk_seed = derived_seed(47017, trial, "walk")
        stream = graph(graph_seed, 64, 80)
        sides = random.Random(walk_seed).choices((0, 1), k=len(stream))
        for size in (64, 80):
            pairs = stream[:size]
            feasible = matching(pairs)["feasible"]
            for budget in (2, 8):
                walk = kick_walk(pairs, budget, sides)
                bfs = augment(pairs, max_evictions=budget)
                if (not check_online(pairs, walk) or not check_online(pairs, bfs)
                        or bfs["max_depth"] > budget
                        or (walk["completed"] or bfs["completed"]) and not feasible):
                    raise RuntimeError(f"invalid placement on trial {trial}")
                stops = [r["first_failed_key"] + 1 for r in (walk, bfs) if not r["completed"]]
                common = min(stops, default=size)
                same_keys = pairs[:common]
                rows.append({
                    "trial": trial, "keys": size, "budget": budget, "graph_seed": graph_seed,
                    "walk_seed": walk_seed, "feasible": int(feasible),
                    "walk_completed": int(walk["completed"]), "bfs_completed": int(bfs["completed"]),
                    "walk_first_failed_key": walk["first_failed_key"],
                    "bfs_first_failed_key": bfs["first_failed_key"],
                    "common_prefix_keys": common,
                    "walk_common_probes": kick_walk(same_keys, budget, sides)["probes"],
                    "bfs_common_probes": augment(same_keys, max_evictions=budget)["probes"]})
    write_csv(out / "bounded-pairs.csv", rows)
    conditions = []
    for size in (64, 80):
        for budget in (2, 8):
            group = [r for r in rows if r["keys"] == size and r["budget"] == budget]
            deltas = [r["bfs_completed"] - r["walk_completed"] for r in group]
            conditions.append({
                "keys": size, "budget": budget, "trials": len(group),
                "full_feasible": sum(r["feasible"] for r in group),
                "walk_completions": sum(r["walk_completed"] for r in group),
                "bfs_completions": sum(r["bfs_completed"] for r in group),
                "only_bfs_completes": deltas.count(1), "only_walk_completes": deltas.count(-1),
                "completion_difference": sum(deltas) / len(group),
                "paired_95_percentile": bootstrap(deltas),
                "median_bfs_minus_walk_common_probes": median(
                    r["bfs_common_probes"] - r["walk_common_probes"] for r in group)})
    return conditions


def order_comparison(out):
    source = Path(__file__).resolve().parent / "examples" / "mixed.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    orders = sorted(set(permutations(map(tuple, data["pairs"]))))
    counts = Counter()
    rows = []
    for index, order in enumerate(orders):
        width, pairs = instance({"width": data["width"], "pairs": list(map(list, order))})
        report = inspect(width, pairs, 1, 1)
        cause, failed = report["decision"], report["walk"]["first_failed_key"]
        counts[cause, failed] += 1
        rows.append({"order": index, "local_pairs": json.dumps(order, separators=(",", ":")),
                     "first_failed_key": failed, "decision": cause,
                     "full_maximum": report["full_graph"]["maximum_placed"]})
    write_csv(out / "orders.csv", rows)
    return [{"decision": cause, "first_failed_key": failed, "orders": count}
            for (cause, failed), count in sorted(counts.items())]


def run_comparison(out):
    out.mkdir(parents=True, exist_ok=True)
    conditions = paired_comparison(out)
    result = {"schema": 1, "conditions": conditions,
              "primary_minimum": 0.05,
              "primary_threshold_met": conditions[0]["completion_difference"] >= 0.05,
              "mixed_orders": order_comparison(out)}
    write_json(out / "comparison.json", result)
    return result
