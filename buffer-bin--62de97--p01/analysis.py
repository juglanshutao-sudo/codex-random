"""Post-review analyses: paired budget tradeoffs and exact complement-family gaps."""
from collections import defaultdict
from statistics import mean
import csv
import json


def complement_proof(items, capacity):
    """Match complementary sizes by arrival ID. A full partition attains the volume bound."""
    pending = defaultdict(list)
    pairs = []
    for i, size in enumerate(items):
        other = pending[capacity - size]
        if other:
            pairs.append([other.pop(), i])
        else:
            pending[size].append(i)
    proof = dict(items=list(items), capacity=capacity, pairs=pairs, exact_optimum=len(pairs))
    check_complement(proof)
    return proof


def check_complement(proof):
    """Check feasibility and optimality directly, independent of the pairing algorithm."""
    if not isinstance(proof, dict):
        raise ValueError("expected complement proof object")
    cap, items, pairs = (proof.get(k) for k in ("capacity", "items", "pairs"))
    if type(cap) is not int or cap <= 0 or not isinstance(items, list) or not isinstance(pairs, list):
        raise ValueError("invalid capacity, items or pairs")
    if any(type(x) is not int or not 1 <= x <= cap for x in items):
        raise ValueError("invalid size in complement proof")
    used = set()
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("expected a pair of arrival indices")
        for i in pair:
            if type(i) is not int or not 0 <= i < len(items) or i in used:
                raise ValueError("invalid or reused arrival index")
            used.add(i)
        if sum(items[i] for i in pair) != cap:
            raise ValueError("pair does not fill a bin exactly")
    claimed = proof.get("exact_optimum")
    if len(used) != len(items) or type(claimed) is not int or claimed != len(pairs):
        raise ValueError("incomplete partition or incorrect optimum")
    return len(pairs)


def budget_tradeoffs(rows, proofs):
    by_family = defaultdict(dict)
    for row in rows:
        by_family[row["family"]][row["seed"], row["batch"]] = row
    for family, data in by_family.items():
        seeds = sorted({seed for seed, batch in data})
        for batch in sorted({batch for seed, batch in data}):
            shifts = [data[s, 1]["bins"] - data[s, batch]["bins"] for s in seeds]
            gaps = ([data[s, batch]["bins"] - proofs[s]["exact_optimum"] for s in seeds]
                    if family == "complement" else [])
            yield dict(family=family, batch=batch, mean_saved=mean(shifts),
                       wins=sum(x > 0 for x in shifts), ties=shifts.count(0), losses=sum(x < 0 for x in shifts),
                       median_delay=mean(data[s, batch]["median_delay"] for s in seeds),
                       p95_delay=mean(data[s, batch]["p95_delay"] for s in seeds),
                       mean_gap_to_proven_optimum=mean(gaps) if gaps else "")


def write_analysis(directory, rows, instantiate):
    proofs = {s:complement_proof(instantiate("complement", s), 100) for s in range(40)}
    with (directory / "complement-proofs.jsonl").open("w") as f:
        for seed, proof in proofs.items():
            f.write(json.dumps(dict(seed=seed, **proof), separators=(",", ":")) + "\n")
    tradeoffs = list(budget_tradeoffs(rows, proofs))
    with (directory / "budget-tradeoffs.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(tradeoffs[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(tradeoffs)
