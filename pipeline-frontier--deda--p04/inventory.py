"""Serial inventory experiment. All flows are integer units."""
from collections import deque
from dataclasses import dataclass
import random

POLICIES = ("mean", "seasonal", "corrected")
SCENARIOS = ("constant", "season", "flip", "step")
PROFILE = (4, 4, 5, 7, 10, 13, 15, 16, 13, 9, 6, 5)
PERIOD = len(PROFILE)
STEPS, WARMUP, CHANGE = 120, 36, 72


def demand_path(scenario, seed):
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    rng = random.Random(seed)
    data = []
    for t in range(-2 * PERIOD, STEPS):
        noise = rng.choice((-2, -1, 0, 0, 0, 1, 2))
        offset = PERIOD // 2 if scenario == "flip" and t >= CHANGE else 0
        level = 6 if scenario == "step" and t >= CHANGE else 0
        value = PROFILE[(t + offset) % PERIOD] + level + noise
        data.append(9 if scenario == "constant" else value)
    return tuple(data[:2 * PERIOD]), tuple(data[2 * PERIOD:])


def targets(history, policy, retail_lead, supply_lead, buffer):
    """Order before the demand in history's next (unobserved) period."""
    if policy == "mean":
        denominator = PERIOD
        numerators = [sum(history[-PERIOD:])] * PERIOD
    elif policy == "seasonal":
        denominator = 1
        numerators = history[-PERIOD:]
    elif policy == "corrected":
        denominator = 3
        residual_sum = sum(history[-i] - history[-PERIOD-i] for i in (1, 2, 3))
        numerators = [max(0, 3 * x + residual_sum) for x in history[-PERIOD:]]
    else:
        raise ValueError("unknown policy")

    def cover(horizon):
        cycles, suffix = divmod(horizon, PERIOD)
        demand_numerator = cycles * sum(numerators) + sum(numerators[:suffix])
        return (demand_numerator + denominator - 1) // denominator

    return cover(retail_lead + 1) + buffer, cover(retail_lead + supply_lead + 1) + 2 * buffer


@dataclass(frozen=True)
class Row:
    t: int
    demand: int
    supply_received: int
    retail_received: int
    old_fill: int
    retail_target: int
    system_target: int
    retail_order: int
    supply_order: int
    transfer: int
    immediate: int
    backlog: int
    open_retail: int
    store: int
    depot: int
    retail_road: int
    supply_road: int
    holding: float
    penalty: int


def simulate(prehistory, demand, policy, retail_lead, supply_lead, buffer):
    if len(prehistory) < 2 * PERIOD:
        raise ValueError("24 warm-history periods required")
    if min(retail_lead, supply_lead) < 1 or buffer < 0:
        raise ValueError("positive lead times and nonnegative buffer required")
    if any(type(x) is not int or x < 0 for x in (*prehistory, *demand)):
        raise ValueError("demand must be a nonnegative integer")
    history = list(prehistory[-2 * PERIOD:])
    store, depot = 16, 24
    backlog = open_retail = 0
    retail_pipe, supply_pipe = (deque([0] * lead) for lead in (retail_lead, supply_lead))
    ordered = filled = requested = transferred = observed = 0
    for t in range(len(demand)):
        retail_received, supply_received = retail_pipe.popleft(), supply_pipe.popleft()
        depot += supply_received
        store += retail_received
        old_fill = min(store, backlog)
        store -= old_fill
        backlog -= old_fill
        retail_target, system_target = targets(history, policy, retail_lead, supply_lead, buffer)
        retail_position = store + sum(retail_pipe) + open_retail - backlog
        system_position = store + depot + sum(retail_pipe) + sum(supply_pipe) - backlog
        retail_order = max(0, retail_target - retail_position)
        supply_order = max(0, system_target - system_position)
        open_retail += retail_order
        transfer = min(depot, open_retail)
        depot -= transfer
        open_retail -= transfer
        retail_pipe.append(transfer)
        supply_pipe.append(supply_order)

        new = demand[t]
        immediate = min(store, new)
        store -= immediate
        backlog += new - immediate
        history = history[1:] + [new]
        ordered += supply_order
        filled += old_fill + immediate
        requested += retail_order
        transferred += transfer
        observed += new
        retail_road, supply_road = sum(retail_pipe), sum(supply_pipe)
        if (40 + ordered != filled + store + depot + retail_road + supply_road
                or observed != filled + backlog or requested != transferred + open_retail):
            raise ArithmeticError(f"flow balance failed in period {t}")
        yield Row(t, new, supply_received, retail_received, old_fill, retail_target, system_target,
                  retail_order, supply_order, transfer, immediate, backlog, open_retail, store,
                  depot, retail_road, supply_road, store + .5 * depot, 6 * backlog)


def metrics(rows):
    d = sum(r.demand for r in rows)
    return {
        "fill": sum(r.immediate for r in rows) / d if d else None,
        "holding": sum(r.holding for r in rows) / len(rows),
        "penalty": sum(r.penalty for r in rows) / len(rows),
        "cost": sum(r.holding + r.penalty for r in rows) / len(rows),
    }
