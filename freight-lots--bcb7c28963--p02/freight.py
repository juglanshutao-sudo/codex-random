"""Single-dispatch, fixed-charge lateral stock transfers. Costs and units are integral."""
import argparse
import json
from functools import lru_cache
from pathlib import Path

POLICIES = ("none", "unit", "batch", "exact")


def natural(value):
    return type(value) is int and value >= 0


def check_case(case):
    keys = ("supply", "demand", "penalty", "routes")
    if not isinstance(case, dict) or any(not isinstance(case.get(k), list) for k in keys):
        raise ValueError("expected lists for supply, demand, penalty and routes")
    if len(case["demand"]) != len(case["penalty"]):
        raise ValueError("one penalty is required for each receiver")
    for k in keys[:3]:
        if not all(natural(v) for v in case[k]):
            raise ValueError(f"{k} must contain nonnegative integers")
    seen = set()
    for route in case["routes"]:
        if not isinstance(route, list) or len(route) != 5 or not all(map(natural, route)):
            raise ValueError("each route needs five nonnegative integers")
        i, j, *_ = route
        if i >= len(case["supply"]) or j >= len(case["demand"]) or (i, j) in seen:
            raise ValueError("invalid or duplicate route endpoints")
        seen.add((i, j))


def score(case, flow):
    """Validate a vector aligned with case['routes'] and provide an auditable ledger."""
    check_case(case)
    if len(flow) != len(case["routes"]) or not all(map(natural, flow)):
        raise ValueError("flow must provide an integer quantity for each route")
    left, unmet = case["supply"].copy(), case["demand"].copy()
    fixed = variable = 0
    shipments = []
    for q, (i, j, cap, setup, unit) in zip(flow, case["routes"]):
        if not q:
            continue
        if q > cap:
            raise ValueError("route capacity exceeded")
        left[i] -= q
        unmet[j] -= q
        fixed += setup
        variable += q * unit
        shipments.append([i, j, q])
    if min(left + unmet, default=0) < 0:
        raise ValueError("supply or receiver demand exceeded")
    penalty = sum(n * p for n, p in zip(unmet, case["penalty"]))
    demand = sum(case["demand"])
    return dict(total=fixed + variable + penalty, fixed=fixed, variable=variable, shortage=penalty,
                fill_rate=(demand - sum(unmet)) / demand if demand else None, shipments=sorted(shipments),
                leftover=left, unmet=unmet)


def greedy(case, policy, first_route=None):
    left, unmet = case["supply"].copy(), case["demand"].copy()
    flow = [0] * len(case["routes"])
    if first_route is not None:
        i, j, cap, setup, unit = case["routes"][first_route]
        quantity = min(left[i], unmet[j], cap)
        if quantity * (case["penalty"][j] - unit) <= setup:
            return None
        flow[first_route] = quantity
        left[i] -= quantity
        unmet[j] -= quantity
    while True:
        best_gain = 0
        for index, (i, j, cap, setup, unit) in enumerate(case["routes"]):
            quantity = min(left[i], unmet[j], cap - flow[index])
            if policy == "unit":
                quantity = min(quantity, 1)
            gain = quantity * (case["penalty"][j] - unit) - (0 if flow[index] else setup)
            if quantity and gain > best_gain:
                best_gain = gain
                chosen = index, i, j, quantity
        if best_gain == 0:
            return flow
        index, i, j, quantity = chosen
        flow[index] += quantity
        left[i] -= quantity
        unmet[j] -= quantity


def exact(case):
    """Bellman recursion over donors; each action is one feasible outgoing flow vector."""
    groups = [[] for _ in case["supply"]]
    for index, (i, j, cap, setup, unit) in enumerate(case["routes"]):
        groups[i].append((index, j, cap, setup, unit))
    decisions = {}

    @lru_cache(maxsize=None)
    def minimum(donor, unmet):
        if donor == len(groups):
            return sum(n * p for n, p in zip(unmet, case["penalty"]))
        arcs = groups[donor]
        best = None
        remaining = list(unmet)
        amounts = [0] * len(arcs)

        def allocate(k, stock, transport):
            nonlocal best
            if k == len(arcs):
                rest = tuple(remaining)
                cost = transport + minimum(donor + 1, rest)
                if best is None or cost < best:
                    best = cost
                    decisions[donor, unmet] = tuple(amounts), rest
                return
            _, j, cap, setup, unit = arcs[k]
            for q in range(min(stock, remaining[j], cap) + 1):
                amounts[k] = q
                remaining[j] -= q
                allocate(k + 1, stock - q, transport + unit * q + (setup if q else 0))
                remaining[j] += q

        allocate(0, case["supply"][donor], 0)
        return best

    unmet = tuple(case["demand"])
    minimum(0, unmet)
    flow = [0] * len(case["routes"])
    for donor, arcs in enumerate(groups):
        amounts, unmet = decisions[donor, unmet]
        for arc, q in zip(arcs, amounts):
            flow[arc[0]] = q
    minimum.cache_clear()
    return flow


def solve(case, policy):
    check_case(case)
    case = dict(case, routes=sorted(case["routes"]))
    if policy == "multistart":
        # Start with the ordinary batch so a rerun cannot worsen its cost.
        incumbent = score(case, greedy(case, "batch"))
        for index in range(len(case["routes"])):
            flow = greedy(case, "batch", first_route=index)
            if flow is not None:
                trial = score(case, flow)
                if trial["total"] < incumbent["total"]:
                    incumbent = trial
        return incumbent
    if policy == "none":
        flow = [0] * len(case["routes"])
    elif policy == "exact":
        flow = exact(case)
    elif policy in ("unit", "batch"):
        flow = greedy(case, policy)
    else:
        raise ValueError(f"unknown policy {policy}")
    return score(case, flow)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("--policy", choices=(*POLICIES, "multistart"), default="exact")
    args = parser.parse_args()
    try:
        result = solve(json.loads(args.instance.read_text()), args.policy)
    except (OSError, ValueError) as error:
        parser.exit(2, f"invalid case: {error}\n")
    print(json.dumps(result, indent=2))
