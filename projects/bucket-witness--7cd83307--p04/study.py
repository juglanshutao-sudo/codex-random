"""Paired fixed-stream experiment and deterministic data exports."""
import csv
import json
from pathlib import Path
import random

from model import (augment, check_online, derived_seed, kick_walk, matching,
                   verify_matching)


def graph(seed, width, count):
    rng = random.Random(seed)
    return [(rng.randrange(width), width + rng.randrange(width)) for _ in range(count)]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def bootstrap(deltas):
    rng = random.Random(1997)
    size = len(deltas)
    values = sorted(sum(rng.choices(deltas, k=size)) / size for _ in range(4000))
    return [values[99], values[3899]]


def prediction(deltas, minimum):
    value = sum(deltas) / len(deltas)
    return {"pairs": len(deltas), "estimate": value, "paired_95_percentile": bootstrap(deltas) if len(deltas) > 1 else None,
            "interval_status": "estimated" if len(deltas) > 1 else "insufficient_independent_trials",
            "minimum": minimum, "observed_threshold_met": value >= minimum}


def run(out, width, counts, budgets, trials, seed):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for trial in range(trials):
        graph_seed = derived_seed(seed, trial, "graph")
        walk_seed = derived_seed(seed, trial, "walk")
        pairs = graph(graph_seed, width, max(counts))
        sides = random.Random(walk_seed).choices((0, 1), k=len(pairs))
        prefix_feasible = {}
        for count in counts:
            prefix = pairs[:count]
            oracle = matching(prefix)
            bfs = augment(prefix)
            if (not verify_matching(prefix, oracle) or not check_online(prefix, bfs) or
                    oracle["feasible"] != bfs["completed"]):
                raise RuntimeError(f"oracle disagreement on trial {trial}, count {count}")
            for budget in budgets:
                walk = kick_walk(prefix, budget, sides)
                if not check_online(prefix, walk) or (walk["completed"] and not oracle["feasible"]):
                    raise RuntimeError(f"invalid walk on trial {trial}, count {count}, budget {budget}")
                failed = walk["first_failed_key"]
                if failed is not None and failed not in prefix_feasible:
                    short = prefix[:failed + 1]
                    witness = matching(short)
                    if not verify_matching(short, witness):
                        raise RuntimeError("invalid stopped-prefix certificate")
                    prefix_feasible[failed] = witness["feasible"]
                rows.append({
                    "trial": trial, "graph_seed": graph_seed, "walk_seed": walk_seed,
                    "width": width, "keys": count, "load": count / (2 * width), "budget": budget,
                    "full_feasible": int(oracle["feasible"]), "maximum_placed": oracle["maximum_placed"],
                    "walk_complete": int(walk["completed"]), "first_failed_key": failed,
                    "fail_prefix_feasible": None if failed is None else int(prefix_feasible[failed]),
                    "walk_probes": walk["probes"], "committed_evictions": walk["committed_evictions"],
                    "bfs_complete": int(bfs["completed"]), "bfs_probes": bfs["probes"],
                    "bfs_first_failed_key": bfs["first_failed_key"], "bfs_max_depth": bfs["max_depth"],
                    "bfs_evictions": bfs["committed_evictions"]})
    write_csv(out / "trials.csv", rows)
    summary = []
    by_condition = {}
    for count in counts:
        for budget in budgets:
            group = [r for r in rows if r["keys"] == count and r["budget"] == budget]
            by_condition[count, budget] = group
            feasible = sum(r["full_feasible"] for r in group)
            done = sum(r["walk_complete"] for r in group)
            early = sum(r["fail_prefix_feasible"] == 1 for r in group)
            summary.append({"keys": count, "load": count / (2 * width), "budget": budget,
                            "trials": len(group), "completed": done, "feasible_full": feasible,
                            "miss_rate_all": (feasible - done) / trials,
                            "miss_rate_given_feasible": (feasible - done) / feasible if feasible else None,
                            "feasible_full_misses": feasible - done, "impossible_full": trials - feasible,
                            "stopped_on_feasible_prefix": early,
                            "early_stop_then_impossible": early - (feasible - done)})
    write_csv(out / "load-curves.csv", summary)
    hypotheses = {}
    if width == 64 and (64, 2) in by_condition and (64, 8) in by_condition:
        differences = [r8["walk_complete"] - r2["walk_complete"]
                       for r2, r8 in zip(by_condition[64, 2], by_condition[64, 8])]
        hypotheses["H1_gap_reduction"] = prediction(differences, 0.10)
    if width == 64 and {48, 80}.issubset(counts):
        differences = [a["full_feasible"] - b["full_feasible"]
                       for a, b in zip(by_condition[48, budgets[0]], by_condition[80, budgets[0]])]
        hypotheses["H2_structural_increase"] = prediction(differences, 0.25)
    registered = (width, counts, budgets, trials, seed) == (64, [48, 60, 64, 72, 80], [0, 2, 8, 32], 128, 47017)
    report = {"schema": 2, "run_type": "registered_configuration" if registered else "custom_configuration", "width": width, "key_counts": counts, "budgets": budgets,
              "trials": trials, "master_seed": seed, "raw_rows": len(rows),
              "certificate_checks": "passed", "hypotheses": hypotheses}
    write_json(out / "study.json", report)
    return report
