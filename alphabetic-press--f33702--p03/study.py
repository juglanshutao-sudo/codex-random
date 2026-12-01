"""Reproduce the prospective trials, hypotheses and example witnesses."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from frames import book_for, decode, encode
from prefix import METHODS


def rank_order(seed, n):
    def rank(i):
        raw = f"alphabetic-press/v1/{seed}/{i}".encode("ascii")
        return hashlib.sha256(raw).digest(), i
    return sorted(range(n), key=rank)


def measure(weights):
    table = [[str(i), w] for i, w in enumerate(weights)]
    books = {method: book_for(table, method) for method in METHODS}
    message = [s for s, _ in reversed(table)]
    for book in books.values():
        if decode(book, encode(book, message)) != message:
            raise AssertionError("codebook failed round trip")
    return {method: b["weighted_bits"] for method, b in books.items()}


def run_study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    best = None
    for n in (4, 8, 16, 32):
        families = {"flat": [1]*n, "spike": [64] + [1]*(n-1),
                    "harmonic": [1024//(i+1) for i in range(n)],
                    "steps": [2**((n-1-i)//max(1,n//5)) for i in range(n)]}
        for family, base in families.items():
            orders = [("original", list(range(n))), ("reverse", list(reversed(range(n))))]
            orders.extend((str(seed), rank_order(seed, n)) for seed in range(16))
            first_huffman = None
            for order_name, perm in orders:
                weights = [base[i] for i in perm]
                costs = measure(weights)
                total = sum(weights)
                order_loss = costs["optimal"] - costs["huffman"]
                split_loss = costs["greedy"] - costs["optimal"]
                if min(order_loss, split_loss) < 0:
                    raise AssertionError((weights, costs))
                if first_huffman is None:
                    first_huffman = costs["huffman"]
                if first_huffman != costs["huffman"]:
                    raise AssertionError("unrestricted cost changed under permutation")
                row = dict(n=n, family=family, order=order_name, weights=" ".join(map(str,weights)),
                           total_weight=total, **costs, order_loss=order_loss, split_loss=split_loss)
                rows.append(row)
                gap = Fraction(split_loss, total)
                if best is None or gap > best[0]:
                    best = (gap, weights, row)
    with (out/"trials.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    edge, middle = [64] + [1]*15, [1]*16
    middle[7] = 64
    edge_cost, middle_cost = measure(edge), measure(middle)
    reverse_cost = measure(list(reversed(middle)))
    if reverse_cost["optimal"] != middle_cost["optimal"]:
        raise AssertionError("optimal cost changed under reversal")
    delta = Fraction(middle_cost["optimal"] - edge_cost["optimal"], sum(edge))
    target = [r for r in rows if (r["n"], r["family"]) == (16, "harmonic") and r["order"].isdigit()]
    passing = [r["order"] for r in target if 50*r["split_loss"] >= r["total_weight"]]
    summary = {"trial_rows": len(rows), "h1": {"edge": edge_cost, "middle": middle_cost,
               "increase_bits_per_symbol": str(delta), "threshold": "2/5", "supported": delta >= Fraction(2,5)},
               "h2": {"threshold_bits_per_symbol": "1/50", "required": 8, "trials": len(target),
                      "passing_seeds": passing, "supported": len(passing) >= 8}}
    gap, weights, row = best
    summary["largest_observed_greedy_gap"] = {"bits_per_symbol": str(gap), "row": row}
    table = [[str(i), w] for i, w in enumerate(weights)]
    witness = {method: book_for(table, method) for method in METHODS}
    for name, data in (("summary", summary), ("witness", witness)):
        (out/(name+".json")).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="directory for trials.csv, summary.json, witness.json")
    print(json.dumps(run_study(p.parse_args().out), indent=2))
