"""Recreate raw measurements. All inputs are artificial and deterministic."""
import argparse
import csv
import json
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

from panel import audit
from verify import verify

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"


def load_case(stem):
    return json.loads((ROOT / "examples" / (stem + ".json")).read_text())


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def graph_case(k, mask):
    # A forbidden pair carries its own unique shared tag.
    ids = [chr(65+i) for i in range(k)]
    edges = list(combinations(ids, 2))
    allowed = [edge for j, edge in enumerate(edges) if mask & (1 << j)]
    forbidden = [edge for edge in edges if edge not in allowed]
    people = [{"id": p, "tags": ["".join(e) for e in forbidden if p in e]} for p in ids]
    quotas = [{"all": ["".join(e)], "min": 0, "max": 1} for e in forbidden]
    return {"title": f"合格配对图 {k}/{mask}", "people": people, "seats": 2, "quotas": quotas}, allowed


def independent(allowed, ids, budget):
    # Build individual counts directly from ordered draws, with no weights,
    # quota filtering, or objective helper shared with the production solver.
    return max(min(sum(p in pair for pair in ticket_sequence) for p in ids)
               for ticket_sequence in product(allowed, repeat=budget))


def check_row(case, row):
    seats = case["seats"]
    lookup = {p["id"]: set(p["tags"]) for p in case["people"]}
    for members in row["panels"]:
        assert len(set(members)) == len(members) == seats
        for quota in case["quotas"]:
            n = sum(all(tag in lookup[p] for tag in quota["all"]) for p in members)
            assert quota["min"] <= n <= quota["max"]
    for name in ("uniform", "rounded", "repaired", "optimal"):
        audit_data = row[name]
        weights = audit_data["weights"]
        total = audit_data["denominator"]
        assert len(weights) == len(row["panels"])
        assert all(type(w) is int and w >= 0 for w in weights)
        assert sum(weights) == total == (len(weights) if name == "uniform" else row["budget"])
        for person in lookup:
            count = sum(w for w, members in zip(weights, row["panels"]) if person in members)
            assert count == audit_data["counts"][person]
            assert Fraction(count, total) == Fraction(audit_data["marginals"][person])
        margins = list(map(Fraction, audit_data["marginals"].values()))
        assert sum(margins) == seats and min(margins) == Fraction(audit_data["minimum"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EVIDENCE, help="原始数据输出目录")
    output = parser.parse_args().out
    output.mkdir(exist_ok=True, parents=True)
    named = []
    for name, budgets in [("crossing", range(1, 13)), ("relaxed", range(1, 9)),
                          ("symmetric", range(1, 9)), ("excluded", range(1, 9)), ("impossible", [2]),
                          ("star", range(1, 7)), ("large", [1])]:
        case = load_case(name)
        for budget in budgets:
            row = audit(case, budget)
            if name == "impossible":
                assert row["status"] == "infeasible" and not row["panels"]
            else:
                assert row["status"] == "ok"
                check_row(case, row)
            verify(case,row)
            named.append(dict(case=name, **row))
    with (output/"cases.jsonl").open("w", encoding="utf-8") as stream:
        for row in named:
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=stream)
    family = []
    for mask in range(1, 64):
        case, allowed = graph_case(4, mask)
        for budget in range(1, 5):
            row = audit(case, budget)
            assert [tuple(p) for p in row["panels"]] == allowed
            check_row(case, row)
            verify(case,row)
            c = row["continuous"]
            oracle = independent(allowed, "ABCD", budget)
            assert Fraction(oracle, budget) == Fraction(row["optimal"]["minimum"])
            family.append(dict(mask=mask, allowed=" ".join("".join(e) for e in allowed),
                               budget=budget, books=row["books"], ordered=len(allowed)**budget,
                               structural_zero=" ".join(row["structural_zero"]),
                               uniform=row["uniform"]["minimum"], rounded=row["rounded"]["minimum"],
                               repaired=row["repaired"]["minimum"], optimal=row["optimal"]["minimum"],
                               oracle_min_count=oracle, continuous_status=c["status"],
                               continuous_lower=c["lower"],continuous_upper=c["upper"],
                               loss_lower=c["loss_lower"],loss_upper=c["loss_upper"],
                               committee_probabilities=" ".join(c["lottery"]),
                               person_prices_ABCD=" ".join(c["person_weights"].values())))
    write_csv(output/"graphs.csv", family)
    drops = doubles = 0
    for i in range(0, len(family), 4):
        rows = family[i:i+4]
        minima = [Fraction(r["optimal"]) for r in rows]
        drops += sum(a > b for a, b in zip(minima, minima[1:]))
        assert minima[1] >= minima[0] and minima[3] >= minima[1]
        doubles += 2
    counts = dict(named_rows=len(named), graph_rows=len(family), graph_masks=63,
                  ordered_draws=sum(r["ordered"] for r in family),
                  adjacent_declines=drops, adjacent_comparisons=63*3, doubling_checks=doubles,
                  optimal_beats_uniform=sum(Fraction(r["optimal"]) > Fraction(r["uniform"]) for r in family),
                  optimal_below_uniform=sum(Fraction(r["optimal"]) < Fraction(r["uniform"]) for r in family),
                  repair_below_optimal=sum(Fraction(r["repaired"]) < Fraction(r["optimal"]) for r in family))
    counts.update(continuous_exact=sum(r["continuous_status"] == "exact" for r in family),
                  zero_ticket_loss=sum(Fraction(r["loss_upper"]) == 0 for r in family),
                  positive_ticket_loss=sum(Fraction(r["loss_lower"]) > 0 for r in family),
                  maximum_ticket_loss=str(max(Fraction(r["loss_upper"]) for r in family)))
    (output/"summary.json").write_text(json.dumps(counts, indent=2)+"\n")
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
