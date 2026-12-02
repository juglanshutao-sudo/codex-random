"""V0: independent small scenario tree with explicit unit-level FIFO."""
import json
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from ledger import Ledger, Scenario

DEFAULT = Path(__file__).parent / "examples/default.json"


def unit_day(stock, demand):
    units = [age for age, count in enumerate(stock, start=1) for _ in range(count)]
    remainder = units[demand:]
    survivors = [age - 1 for age in remainder if age > 1]
    return tuple(survivors.count(i) for i in range(1, len(stock))), max(0, demand-len(units)), remainder.count(1)


def tree(s, stock, regime, days):
    def q_cost(q):
        total = q * F(str(s.purchase))
        for d, prob in zip(s.demand[regime], s.probabilities[regime]):
            survivors, lost, expired = unit_day(stock, d)
            cost = lost * F(str(s.shortage)) + expired * F(str(s.expiry)) + sum(survivors) * F(str(s.holding))
            if days == 1:
                cost += s.liquidation * F(str(s.expiry)) * sum(survivors)
            else:
                state = survivors + (q,)
                p = F(str(s.persistence))
                cost += p * tree(s, state, regime, days-1) + (1-p) * tree(s, state, 1-regime, days-1)
            total += F(str(prob)) * cost
        return total
    return min(q_cost(q) for q in range(s.cap+1 if days > 1 else 1))


def run():
    s = replace(Scenario.read(DEFAULT), cap=1, life=2, days=3, demand=[[0, 1], [1, 2]],
                probabilities=[[0.6, 0.4],[0.3, 0.7]])
    out = {}
    for close in (False, True):
        case = replace(s, liquidation=close)
        direct = sum(tree(case, (0, 0), z, case.days) for z in (0, 1)) / 2
        solver = Ledger(case)
        dp, rules = solver.solve()
        forward = solver.evaluate(rules) @ case.weights()
        assert abs(float(direct)-dp) < 1e-10 and abs(dp-forward) < 1e-10
        out[str(close)] = {"tree_fraction": str(direct), "backward": dp, "forward": float(forward)}
    b = Ledger(s)
    transitions = 0
    for i, initial in enumerate(b.stock):
        for age in range(2):
            for j, demand in enumerate(s.demand[age]):
                stay, lost, expired = unit_day(initial, demand)
                assert sum(initial) == demand-lost+expired+sum(stay)
                assert b.aged[age*b.n+i, j] == np.dot(stay, b.weights[:-1])
                transitions += 1
    for age in (1, 2, 3):
        z = replace(s, life=age, demand=[[0,0],[0,0]])
        assert Ledger(z).solve()[0] == 0
    return {"compared_transitions": transitions, "zero_demand_lifetimes": [1,2,3], "tiny_tree": out}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
