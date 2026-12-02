"""Finite census, with an oracle computed on quarter-rate and quarter-weight integers."""
import csv
import json
from collections import Counter
from itertools import product
from fractions import Fraction as F
from pathlib import Path

from rates import Row, Cell, audit, sign


def oracle_units(n, weight):
    # Coordinates are A1, A2, B1, B2; integer output is in sixteenths.
    return weight * (n[0] - n[2]) + (4-weight) * (n[1] - n[3])


def replace(n, index, value):
    return n[:index] + (value,) + n[index+1:]


def trial(n, weight, mask):
    cells = [Cell(0, 0) if j == mask else Cell(v, 4) for j, v in enumerate(n)]
    rows = [Row(str(s+1), F(w), cells[s], cells[2+s]) for s, w in enumerate((weight, 4-weight))]
    bounded = audit(rows)["standardized"]
    truth16 = oracle_units(n, weight)
    corners = [oracle_units(replace(n, mask, q), weight) for q in (0, 4)]
    low16, high16 = min(corners), max(corners)
    if (bounded["lower"], bounded["upper"]) != (F(low16, 16), F(high16, 16)):
        raise AssertionError((n, weight, mask, "corner mismatch"))
    # Evaluate the actual reported missing-rate assignments independently.
    for key, expected in (("lower", low16), ("upper", high16)):
        witness, = bounded["attaining_missing_rates"][key]
        index = (2 if witness["group"] == "b" else 0) + int(witness["stratum"]) - 1
        if index != mask or oracle_units(replace(n, mask, 4*witness["rate"]), weight) != expected:
            raise AssertionError((n, weight, mask, witness))
    available = []
    for first in (0, 2):
        terms = [(n[i], (weight, 4-weight)[i-first]) for i in (first, first+1) if i != mask]
        available.append(F(sum(q*w for q, w in terms), 4*sum(w for q, w in terms)))
    return {"a1": n[0], "a2": n[1], "b1": n[2], "b2": n[3],
            "weight1_quarters": weight, "mask": ("a1","a2","b1","b2")[mask],
            "truth": F(truth16,16), "truth_sign": sign(truth16),
            "lower": bounded["lower"], "upper": bounded["upper"],
            "oracle_lower": F(low16,16), "oracle_upper": F(high16,16),
            "bounds_call": bounded["sign"], "zero_fill_call": sign(corners[0]),
            "available_case_call": sign(available[0]-available[1])}


def run(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    methods = ("bounds", "zero_fill", "available_case")
    counts = {m: Counter() for m in methods}
    confusion = {m: Counter() for m in methods}
    by_weight = {i: Counter() for i in (1,2,3)}
    directional = Counter()
    total = 0
    with (directory/"trials.csv").open("w", newline="", encoding="utf-8") as f:
        for n in product(range(5), repeat=4):
            for weight, mask in product((1,2,3), range(4)):
                row = trial(n, weight, mask)
                if total == 0:
                    writer = csv.DictWriter(f, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                total += 1
                for m in methods:
                    call = row[m+"_call"]
                    truth = row["truth_sign"]
                    outcome = "abstain" if call == "abstain" else "correct" if call == truth else "wrong"
                    counts[m][outcome] += 1
                    confusion[m][truth+"->"+call] += 1
                    if call in ("positive", "negative"):
                        directional[m] += 1
                    if m == "bounds":
                        by_weight[weight][outcome] += 1
    retention = F(total-counts["bounds"]["abstain"], total-counts["zero_fill"]["abstain"])
    summary = {"trials": total,
               "outcomes": {m:{k:counts[m][k] for k in ("correct","wrong","abstain")} for m in methods},
               "truth_to_call": confusion, "bounds_by_weight_quarters": by_weight,
               "all_class_retention": str(retention),
               "directional_retention": str(F(directional["bounds"], directional["zero_fill"])),
               "hypothesis_supported": counts["bounds"]["wrong"] == 0 and retention >= F(1,4)}
    (directory/"summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return summary
