"""Forward-path integer certificate. Independent of the production Bellman solver."""
import json
from collections import defaultdict
from fractions import Fraction


def exact_cost(stock, events, slots=14):
    # Every state stores path mass, and total lost-sale penalty in cents × mass.
    states = {stock: (1, 0)}
    denominator = sum(weight for _, _, weight in events)
    for _ in range(slots):
        nxt = defaultdict(lambda: [0, 0])
        for inventory, (mass, cost) in states.items():
            for first, switch, weight in events:
                remaining = list(inventory)
                penalty = 0
                if first is not None:
                    if remaining[first]:
                        remaining[first] -= 1
                    elif switch and remaining[1-first]:
                        remaining[1-first] -= 1
                    else:
                        penalty = (300, 400)[first]
                bucket = nxt[tuple(remaining)]
                bucket[0] += mass * weight
                bucket[1] += (cost + mass * penalty) * weight
        states = nxt
    numerator = sum(cost + mass * (45*x + 65*y)
                    for (x, y), (mass, cost) in states.items())
    return Fraction(numerator, 100 * denominator**slots)


def certificate():
    rows = []
    for uv in [(95, 5), (5, 95)]:
        u, v = uv
        events = [(None, False, 2200), (0, True, 49*u), (0, False, 49*(100-u)),
                  (1, True, 29*v), (1, False, 29*(100-v))]
        choices = sorted((exact_cost((x, y), events), x, y)
                         for x in range(9) for y in range(9-x))
        cost, a, b = choices[0]
        rows.append(dict(switch_percent=list(uv), both_sale_prob=[0.49, 0.29],
                         optimal=[a,b], cost_exact=str(cost), cost=float(cost),
                         runner_up_gap=float(choices[1][0]-cost)))
    return rows


if __name__ == "__main__":
    print(json.dumps(certificate(), indent=2))
