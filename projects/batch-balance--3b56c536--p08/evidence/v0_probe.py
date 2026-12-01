"""Direct probe of local greediness vs global exclusivity, using cents."""
from itertools import combinations, product
import json


def probe(bank, ledger):
    choices = {}
    for bank_id, target in bank.items():
        choices[bank_id] = [
            group for k in (2, 1)
            for group in combinations(ledger, k)
            if sum(ledger[item] for item in group) == target
        ]

    used = set()
    greedy = {}
    for bank_id, groups in choices.items():
        for group in groups:
            if used.isdisjoint(group):
                used.update(group)
                greedy[bank_id] = group
                break
    feasible = []
    for allocation in product(*[[()] + groups for groups in choices.values()]):
        items = sum(allocation, ())
        if len(items) == len(set(items)):
            feasible.append(dict(zip(bank, allocation)))
    best = max(sum(bool(g) for g in row.values()) for row in feasible)
    optima = [row for row in feasible if sum(bool(g) for g in row.values()) == best]
    return dict(bank=bank, ledger=ledger, choices=choices, greedy=greedy, optimum=best, optima=optima)


if __name__ == "__main__":
    items = dict(x=6000, y=4000, z=10000)
    bank = dict(A=10000, B=6000)
    print(json.dumps([probe(bank, items), probe(bank, {**items, "w": 6000}),
                      probe({"net": 10000}, {"sale": 10050, "fee": -50})], indent=2))
