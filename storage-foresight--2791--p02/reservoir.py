"""Exact daily single-reservoir model. Water is counted in 10,000 m³ cells."""
import csv
from dataclasses import dataclass
from pathlib import Path

CELL_M3 = 10_000
# rho*g*head*efficiency*volume = 2,501,550,000 J/cell = 694,875 micro-MWh.
ENERGY = 694_875
SHORTAGE_COST = 3_000_000
SPILL_COST = 250_000
TERMINAL_COST = 500_000
SCALE = 1_000_000


@dataclass(frozen=True)
class Config:
    capacity: int = 8
    initial: int = 4
    turbine: int = 3
    target: int = 3

    def __post_init__(self):
        values = (self.capacity, self.initial, self.turbine, self.target)
        if any(type(x) is not int or x < 0 for x in values):
            raise ValueError("capacity, initial, turbine and target must be nonnegative whole cells")
        if max(self.initial, self.target) > self.capacity:
            raise ValueError("initial storage and terminal target must fit capacity")


@dataclass(frozen=True)
class Day:
    inflow: int
    demand: int
    prior: int

    def __post_init__(self):
        if any(type(x) is not int or x < 0 for x in (self.inflow, self.demand, self.prior)):
            raise ValueError("inflow, demand and prior must be nonnegative whole cells")


def read_cases(path: Path):
    cases = {}
    names = ["scenario", "day", "inflow_units", "demand_units", "prior_units"]
    with Path(path).open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, strict=True)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(names):
            raise ValueError("expected CSV columns: " + ", ".join(names))
        for row in reader:
            try:
                if None in row or any(x is None for x in row.values()):
                    raise ValueError("incorrect number of columns")
                name = row["scenario"].strip()
                if not name:
                    raise ValueError("missing scenario")
                days = cases.setdefault(name, [])
                if int(row["day"]) != len(days) + 1:
                    raise ValueError("per scenario, days must start at 1 and be consecutive")
                days.append(Day(*(int(row[k]) for k in names[2:])))
            except (TypeError, ValueError) as err:
                raise ValueError(f"CSV line {reader.line_num}: {err}") from err
    if not cases:
        raise ValueError("CSV contains no observations")
    return cases


def outcome(water, release, capacity):
    """water is the signed balance after requested supply. release is feasible."""
    left = max(0, water) - release
    end = min(capacity, left)
    spill = left - end
    shortage = max(0, -water)
    value = release * ENERGY - shortage * SHORTAGE_COST - spill * SPILL_COST
    return end, spill, shortage, value


def optimal_actions(inflows, demands, cfg, terminal_cost=TERMINAL_COST):
    """Backward induction, with the smallest maximizing release for every state."""
    future = [-terminal_cost * max(0, cfg.target - s) for s in range(cfg.capacity + 1)]
    decisions = []
    for inflow, demand in reversed(list(zip(inflows, demands, strict=True))):
        values = []
        moves = []
        for s in range(cfg.capacity + 1):
            water = s + inflow - demand
            best_value = None
            best_move = 0
            for r in range(min(cfg.turbine, max(0, water)) + 1):
                end, _, _, reward = outcome(water, r, cfg.capacity)
                value = reward + future[end]
                if best_value is None or value > best_value:
                    best_value, best_move = value, r
            values.append(best_value)
            moves.append(best_move)
        decisions.append(moves)
        future = values
    return decisions[::-1]


def forecast(observed, prior_window, bias):
    """Current inflow is observed. Future residual decays by lead, rounded toward zero."""
    residual = observed - prior_window[0]
    predicted = [observed]
    for lead, prior in enumerate(prior_window[1:], 1):
        correction = abs(residual) // (1 + lead)
        if residual < 0:
            correction = -correction
        predicted.append(max(0, prior + correction + bias))
    return predicted


def replay(days, cfg, strategy, *, reserve=None, horizon=4, bias=0, window_cost=TERMINAL_COST):
    if not days or strategy not in ("oracle", "rolling", "reserve"):
        raise ValueError("a nonempty trajectory and a known strategy are required")
    if reserve is None:
        reserve = cfg.capacity // 2
    if type(horizon) is not int or horizon < 1 or type(reserve) is not int or not 0 <= reserve <= cfg.capacity:
        raise ValueError("horizon must be positive and reserve must fit capacity")
    if type(bias) is not int:
        raise ValueError("bias must be an integer")
    if type(window_cost) is not int or window_cost < 0:
        raise ValueError("window cost must be nonnegative integer micro-MWh per cell")
    demands = [d.demand for d in days]  # pre-contracted calendar
    priors = [d.prior for d in days]  # published seasonal signal
    if strategy == "oracle":
        decisions = optimal_actions([d.inflow for d in days], demands, cfg)
    rows = []
    s = cfg.initial
    for t, day in enumerate(days):
        water = s + day.inflow - day.demand
        issued_next = None
        if strategy == "oracle":
            move = decisions[t][s]
        elif strategy == "reserve":
            move = min(cfg.turbine, max(0, water - reserve))
        else:
            window = forecast(day.inflow, priors[t:t+horizon], bias)
            endpoint_cost = window_cost if t+horizon < len(days) else TERMINAL_COST
            move = optimal_actions(window, demands[t:t+horizon], cfg, endpoint_cost)[0][s]
            issued_next = window[1] if len(window) > 1 else None
        end, spill, shortage, reward = outcome(water, move, cfg.capacity)
        rows.append(dict(day=t+1, start_units=s, inflow_units=day.inflow,
                         prior_units=day.prior, forecast_next_units=issued_next,
                         demand_units=day.demand, supplied_units=day.demand-shortage,
                         shortage_units=shortage, turbine_units=move, spill_units=spill,
                         end_units=end, energy_mwh=move*ENERGY/SCALE, reward_micro_mwh_eq=reward))
        s = end
    return rows


def summarize(rows, cfg):
    end = rows[-1]["end_units"]
    terminal = max(0, cfg.target - end) * TERMINAL_COST
    errors = [abs(a["forecast_next_units"] - b["inflow_units"]) for a, b in zip(rows, rows[1:])
              if a["forecast_next_units"] is not None]
    return dict(shortage_m3=CELL_M3*sum(r["shortage_units"] for r in rows),
                spill_m3=CELL_M3*sum(r["spill_units"] for r in rows),
                energy_mwh=sum(r["turbine_units"] for r in rows)*ENERGY/SCALE,
                closing_storage_m3=end*CELL_M3, terminal_cost_mwh_eq=terminal/SCALE,
                score_mwh_eq=(sum(r["reward_micro_mwh_eq"] for r in rows)-terminal)/SCALE,
                forecast_pairs=len(errors),
                forecast_mae_m3=round(CELL_M3*sum(errors)/len(errors), 3) if errors else None)
