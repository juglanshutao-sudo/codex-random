"""Independent tiny-instance oracle: assign each ledger item to a bank or idle."""
from itertools import product
import random
from datetime import date, timedelta
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from allocation import Limits, Row, solve


def exhaustive(bank, ledger, window, group):
    keys = sorted(bank)
    post_ids = sorted(ledger)
    feasible = set()
    best = -1
    for destinations in product(range(len(keys) + 1), repeat=len(post_ids)):
        bins = [[] for _ in keys]
        for post_id, destination in zip(post_ids, destinations):
            if destination != len(keys):
                bins[destination].append(post_id)
        legal = True
        for key, assigned in zip(keys, bins):
            b = bank[key]
            posts = [ledger[p] for p in assigned]
            if len(posts) > group or (posts and sum(p.amount for p in posts) != b.amount):
                legal = False
                break
            if any(p.currency != b.currency or p.account != b.account or
                   abs((p.day - b.day).days) > window for p in posts):
                legal = False
                break
        if not legal:
            continue
        score = sum(map(bool, bins))
        if score > best:
            feasible.clear()
            best = score
        if score == best:
            feasible.add(tuple(map(tuple, bins)))
    return best, feasible


def trial(seed):
    rng = random.Random(seed)
    start = date(2026, 10, 1)
    family = "dense" if seed >= 160 else "mixed"
    def row(key):
        if family == "dense":
            return Row(key, start, rng.choice([-1, 0, 1, 1, 2, 2, 3]), "M", "EUR")
        return Row(key, start + timedelta(days=rng.choice([0, 0, 1, 3])),
                   rng.choice([-2, -1, 0, 1, 1, 2, 2, 3]), rng.choice(["M", "M", "M", "N"]),
                   rng.choice(["EUR", "EUR", "EUR", "GBP"]))
    bank = {key: row(key) for key in ["a", "b", "c"][:rng.randint(1, 3)]}
    ledger = {str(i): row(str(i)) for i in range(rng.randint(1, 5))}
    limits = Limits(window=rng.randint(0, 3), group=rng.randint(1, 3))
    result = solve(bank, ledger, limits)
    best, optima = exhaustive(bank, ledger, limits.window, limits.group)
    def pack(mapping):
        return tuple(tuple(mapping[k]) for k in sorted(bank))
    assert result["complete"] and result["matched_lower"] == best == result["matched_upper"], seed
    assert pack(result["chosen"]) in optima, seed
    for i, key in enumerate(sorted(bank)):
        variants = {alloc[i] for alloc in optima}
        status = "ambiguous" if len(variants) > 1 else "forced" if any(variants) else "unmatched"
        assert result["states"][key] == status, (seed, key, status)
        if status == "ambiguous":
            component = next(c for c in result["components"] if key in c["banks"])
            alternate = next(alt["allocation"] for alt in component["alternatives"] if alt["for_bank"] == key)
            assert alternate[key] != component["primary"][key], seed
            assert pack({**result["chosen"], **alternate}) in optima, seed
    return dict(seed=seed, family=family, bank_rows=len(bank), posting_rows=len(ledger), window=limits.window,
                max_group=limits.group, oracle_optimum=best, optima=len(optima),
                reported_optimum=result["matched_lower"], statuses=result["states"])


def raw_trials():
    return [trial(seed) for seed in range(224)]


if __name__ == "__main__":
    print(json.dumps(raw_trials(), sort_keys=True, indent=2))
