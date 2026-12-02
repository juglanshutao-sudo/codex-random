"""Regenerate the controlled experiment and the bounded witness hunt."""
import argparse
from collections import Counter
from itertools import combinations_with_replacement
import json
from pathlib import Path
import random
from statistics import mean

from shelf import greedy, solve

FAMILIES = ("uniform", "threshold", "triples", "pairs")


def subset_dp(capacity, items):
    """Lexicographically minimize (bin count, last-bin load) over all item orders."""
    states = [(0, 0)]
    for mask in range(1, 1 << len(items)):
        best = (len(items) + 1, capacity)
        remaining = mask
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            v = items[bit.bit_length() - 1]
            count, load = states[mask ^ bit]
            candidate = (count, load + v) if count and load + v <= capacity else (count + 1, v)
            best = min(best, candidate)
        states.append(best)
    return states[-1][0]


def family(name, seed):
    r = random.Random(seed)
    if name == "uniform":
        items = [r.randint(1, 59) for _ in range(18)]
    elif name == "threshold":
        items = r.choices((19, 20, 21, 29, 30, 31), k=18)
    elif name == "triples":
        items = []
        for _ in range(6):
            a, b = r.randint(12, 24), r.randint(12, 24)
            items.extend((a, b, 60 - a - b))
    elif name == "pairs":
        items = []
        for _ in range(9):
            a = r.randint(1, 29)
            items.extend((a, 60 - a))
    else:
        raise ValueError(name)
    r.shuffle(items)
    return items


def census():
    for n in range(1, 10):
        yield from combinations_with_replacement(range(1, 10), n)


def random_cases():
    for seed in range(710000, 740000):
        r = random.Random(seed)
        yield [r.randint(5, 39) for _ in range(r.randint(12, 24))]


def hunt(capacity, cases, first_id):
    counts = Counter()
    witnesses = {}
    for case_id, items in enumerate(cases, first_id):
        order = sorted(range(len(items)), key=lambda i: -items[i])
        a = len(greedy(capacity, items, order, False)["bins"])
        b = len(greedy(capacity, items, order, True)["bins"])
        direction = "ffd_wins" if a < b else "bfd_wins" if b < a else "tie"
        counts[direction] += 1
        if direction != "tie" and direction not in witnesses:
            witnesses[direction] = {"id": case_id, **solve(capacity, items, pruning="classic")}
    return {"count": sum(counts.values()), "outcomes": dict(counts), "first": witnesses}


def summarize(rows):
    exact = [r for r in rows if r["lower"] == r["upper"]]
    out = {"total": len(rows), "exact": len(exact), "unfinished": len(rows) - len(exact),
           "dfs_nodes_sum": sum(r["nodes"] for r in rows),
           "dfs_nodes_max": max(r["nodes"] for r in rows)}
    differences = Counter(len(r["bfd"]["bins"]) - len(r["ffd"]["bins"]) for r in rows)
    out["bfd_minus_ffd"] = dict(sorted(differences.items()))
    for label in ("ffd", "bfd"):
        gaps = [len(r[label]["bins"]) - r["lower"] for r in exact]
        out[label] = {"optimal_hits": gaps.count(0), "mean_gap": mean(gaps) if gaps else None,
                      "max_gap": max(gaps) if gaps else None,
                      "mean_probes": mean(r[label]["probes"] for r in rows)}
    return out


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    stats = {}
    with (out / "cases.jsonl").open("w", encoding="utf8") as stream:
        for name in FAMILIES:
            rows = []
            for seed in range(20261202, 20261322):
                row = {"family": name, "seed": seed, **solve(60, family(name, seed), pruning="classic")}
                if name in ("pairs", "triples"):
                    expected = 9 if name == "pairs" else 6
                    assert row["lower"] <= expected <= row["upper"]
                if row["lower"] == row["upper"]:
                    assert 9 * len(row["ffd"]["bins"]) <= 11 * row["lower"] + 6
                stream.write(json.dumps(row, separators=(",", ":")) + "\n")
                rows.append(row)
            stats[name] = summarize(rows)
    write(out / "summary.json", stats)
    search = {"census": hunt(10, census(), 0), "seeded": hunt(60, random_cases(), 710000)}
    write(out / "hunt.json", search)
    return stats, search


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    stats, search = run(args.out)
    for label, group in stats.items():
        print(label, json.dumps(group))
    for label, group in search.items():
        print(label, group["count"], group["outcomes"])
