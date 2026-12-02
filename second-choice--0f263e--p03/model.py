"""Two-item lost-sales decision model. Python standard library."""
import math
from dataclasses import dataclass


def pair(values, label):
    if not isinstance(values, (list, tuple)) or len(values) != 2:
        raise ValueError(f"{label} must have two numbers")
    if any(type(x) not in (int, float) or not math.isfinite(x) or x < 0 for x in values):
        raise ValueError(f"{label} requires finite nonnegative numbers")
    return tuple(values)


def positive_int(x, label, minimum, maximum):
    if type(x) != int or not minimum <= x <= maximum:
        raise ValueError(f"{label} must be an integer in [{minimum}, {maximum}]")
    return x


@dataclass(frozen=True)
class Shelf:
    capacity: int
    slots: int
    leftover: tuple
    lost: tuple

    @classmethod
    def read(cls, obj):
        return cls(positive_int(obj["capacity"], "capacity", 0, 80),
                   positive_int(obj["slots"], "slots", 1, 300),
                   pair(obj["leftover"], "leftover costs"), pair(obj["lost"], "lost costs"))


def check_probs(values):
    if not isinstance(values, (tuple, list)) or len(values) != 4:
        raise ValueError("prob must contain pA, pB, A_to_B, B_to_A")
    a, b = pair(values[:2], "primary probabilities")
    u, v = pair(values[2:], "substitution probabilities")
    if a+b > 1 or max(u,v) > 1:
        raise ValueError("invalid probabilities")
    return a, b, u, v


def cost_surface(probs, shelf):
    a, b, u, v = check_probs(probs)
    states = [(x,y) for x in range(shelf.capacity+1) for y in range(shelf.capacity+1-x)]
    prev = {(x,y): x*shelf.leftover[0]+y*shelf.leftover[1] for x,y in states}
    for _ in range(shelf.slots):
        nxt = {}
        for x,y in states:
            sales_a = (a + (0 if y else b*v)) if x else 0
            sales_b = (b + (0 if x else a*u)) if y else 0
            missed_a = 0 if x else a*(1-u if y else 1)
            missed_b = 0 if y else b*(1-v if x else 1)
            cost = (1-sales_a-sales_b)*prev[x,y]
            if x:
                cost += sales_a*prev[x-1,y]
            if y:
                cost += sales_b*prev[x,y-1]
            nxt[x,y] = cost + missed_a*shelf.lost[0] + missed_b*shelf.lost[1]
        prev = nxt
    return prev


def optimal(probs, shelf):
    surface = cost_surface(probs, shelf)
    stock = min(surface, key=lambda stock: (surface[stock], sum(stock), stock))
    return stock, surface[stock]


def validate_log(counts):
    if set(counts) - {"AB", "A", "B", "-"}:
        raise ValueError("state must be AB, A, B, or -")
    for state, (n, a, b) in counts.items():
        if any(type(v) != int or v < 0 for v in (n,a,b)) or a+b > n:
            raise ValueError(f"invalid exposure or sales in {state}")
        if ("A" not in state and a) or ("B" not in state and b):
            raise ValueError("sale of unavailable product")
    if not sum(row[0] for row in counts.values()):
        raise ValueError("at least one exposure is required")


def fit(counts):
    validate_log(counts)
    def rate(state, idx):
        n, *sales = counts.get(state, (0,0,0))
        return sales[idx]/n if n else None
    a, b = rate("AB", 0), rate("AB", 1)
    issues, raw, bounded = [], [], []
    for state, idx, base, source, name in [("B",1,b,a,"A_to_B"), ("A",0,a,b,"B_to_A")]:
        observed = rate(state, idx)
        if observed is None or base is None or not source:
            issues.append(f"{name}: missing {state}/AB exposure or zero empirical source demand")
            raw.append(None)
            bounded.append(None)
        else:
            ratio = (observed-base)/source
            raw.append(ratio)
            bounded.append(min(1, max(0, ratio)))
    return dict(p_A=a, p_B=b, raw=raw, switch=bounded, issues=issues,
                identified=not issues)


def naive(counts):
    total, a, b = map(sum, zip(*counts.values()))
    return a/total, b/total, 0, 0


def draw(rng, probs):
    a, b, u, v = probs
    first, willingness = rng.random(), rng.random()
    if first < a:
        return 0, willingness < u
    if first < a+b:
        return 1, willingness < v
    return -1, False


def sale(first, switch, a, b):
    if first == 0:
        return 0 if a else (1 if b and switch else -1)
    if first == 1:
        return 1 if b else (0 if a and switch else -1)
    return -1


def replay(days, stock, shelf):
    cost, demand, sold, first_sales = 0, 0, 0, 0
    for customers in days:
        a, b = stock
        for first, switch in customers:
            if first < 0:
                continue
            demand += 1
            bought = sale(first, switch, a, b)
            if bought < 0:
                cost += shelf.lost[first]
            else:
                sold += 1
                first_sales += int(bought == first)
                a -= int(bought == 0)
                b -= int(bought == 1)
        cost += a*shelf.leftover[0]+b*shelf.leftover[1]
    return dict(cost=cost/len(days), demand=demand, sold=sold, first=first_sales,
                fill=sold/demand if demand else None,
                first_fill=first_sales/demand if demand else None)
