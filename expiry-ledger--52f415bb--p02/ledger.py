"""Finite-horizon FIFO inventory with next-day delivery and lost sales."""
import itertools
import json
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

METRICS = ("orders", "held_units_days", "lost_units", "expired_units", "ending_units")


@dataclass(frozen=True)
class Scenario:
    life: int
    cap: int
    days: int
    persistence: float
    demand: list
    probabilities: list
    purchase: float
    holding: float
    shortage: float
    expiry: float
    liquidation: bool

    @classmethod
    def read(cls, path):
        values = json.loads(Path(path).read_text())
        required = {field.name for field in fields(cls)}
        if not isinstance(values, dict) or set(values) != required:
            raise ValueError(f"scenario requires exactly these keys: {sorted(required)}")
        data = cls(**values)
        data.validate()
        return data

    def validate(self):
        for key in ("life", "cap", "days"):
            if type(getattr(self, key)) is not int or getattr(self, key) < 1:
                raise ValueError(f"{key} must be a positive integer")
        if self.life > 8 or self.cap > 12 or (self.cap + 1) ** self.life > 5000 or self.days > 180:
            raise ValueError("exact engine supports life <= 8, cap <= 12, up to 5000 age vectors and 180 days")
        if type(self.liquidation) is not bool:
            raise ValueError("liquidation must be true or false")
        if not 0 <= self.persistence <= 1:
            raise ValueError("persistence must be in [0,1]")
        for key in ("purchase", "holding", "shortage", "expiry"):
            value = getattr(self, key)
            if not isinstance(value, (float, int)) or not np.isfinite(value) or value < 0:
                raise ValueError(f"{key} must be finite and nonnegative")
        if len(self.demand) != 2 or len(self.probabilities) != 2:
            raise ValueError("two states, low and high, are required")
        if len(self.demand[0]) != len(self.demand[1]):
            raise ValueError("supply the same number of demand outcomes per state (zeros allowed)")
        for ds, ps in zip(self.demand, self.probabilities):
            if len(ds) != len(ps) or not ds or any(type(d) is not int or d < 0 for d in ds):
                raise ValueError("each demand must be a nonnegative integer with one probability")
            if not np.all(np.isfinite(ps)) or min(ps) < 0 or not np.isclose(sum(ps), 1, rtol=0, atol=1e-12):
                raise ValueError("each row of probabilities must be nonnegative and sum to one")

    def weights(self):
        return np.array([self.purchase, self.holding, self.shortage, self.expiry,
                         self.expiry if self.liquidation else 0.0])


class Ledger:
    def __init__(self, scenario):
        scenario.validate()
        self.s = scenario
        self.stock = np.array(list(itertools.product(range(scenario.cap + 1), repeat=scenario.life)))
        self.n = len(self.stock)
        self.size = 2 * self.n
        self.index = np.arange(self.size)
        self.regime = self.index // self.n
        self.total = self.stock.sum(axis=1)
        self.demand = np.array(scenario.demand)
        self.pr = np.array(scenario.probabilities)[self.regime]
        self.q = np.arange(scenario.cap + 1)
        self.weights = (scenario.cap + 1) ** np.arange(scenario.life - 1, -1, -1)
        self.initial = np.zeros(self.size)
        self.initial[[0, self.n]] = 0.5
        # Every survivor moves one bucket left. Tomorrow's order occupies the last bucket.
        stocks = self.stock[self.index % self.n, None, :]
        demand = self.demand[self.regime]
        before = np.cumsum(stocks, axis=2) - stocks
        remain = np.maximum(0, stocks - np.maximum(0, demand[:, :, None] - before))
        self.aged = remain[:, :, 1:] @ self.weights[:-1]
        lost = np.maximum(0, demand - stocks.sum(axis=2))
        self.expired = (self.pr * remain[:, :, 0]).sum(axis=1)
        self.held = (self.pr * remain[:, :, 1:].sum(axis=2)).sum(axis=1)
        self.lost = (self.pr * lost).sum(axis=1)
        self.no_order = np.zeros(self.size, dtype=int)

    def targets(self, a, b, corrected):
        levels = np.where(self.regime == 0, a, b)
        adjustment = self.expired if corrected else 0
        raw = levels - self.total[self.index % self.n] + adjustment
        # Half-up rounding; tolerate representation error in exact half ties.
        return np.clip(np.floor(raw + 0.5 + 1e-12), 0, self.s.cap).astype(int)

    def kernel(self, actions):
        left = self.aged + actions[:, None]
        rows = np.broadcast_to(self.index[:, None], left.shape)
        same = left + self.regime[:, None] * self.n
        switch = left + (1 - self.regime[:, None]) * self.n
        data = np.concatenate((self.pr * self.s.persistence, self.pr * (1 - self.s.persistence)), axis=1)
        dest = np.concatenate((same, switch), axis=1)
        src = np.concatenate((rows, rows), axis=1)
        # Columns are today's states, rows are tomorrow's states.
        return csr_matrix((data.ravel(), (dest.ravel(), src.ravel())), shape=(self.size, self.size))

    def solve(self):
        s = self.s
        immediate = self.lost * s.shortage + self.expired * s.expiry + self.held * s.holding
        value = immediate + (s.expiry * self.held if s.liquidation else 0)
        rules = [self.no_order]
        nxt = self.aged[:, :, None] + self.q
        for _ in range(1, s.days):
            low, high = np.split(value, 2)
            mixtures = np.stack((s.persistence * low + (1-s.persistence) * high,
                                 s.persistence * high + (1-s.persistence) * low))
            future = mixtures[self.regime[:, None, None], nxt]
            action_values = (self.pr[:, :, None] * future).sum(axis=1) + s.purchase * self.q
            best = np.argmin(action_values, axis=1)
            value = immediate + action_values[self.index, best]
            rules.append(best)
        return float(self.initial @ value), rules[::-1]

    def evaluate(self, actions, stationary=False):
        # Sum occupancies to obtain each expected cost component exactly.
        day = self.initial.copy()
        visits = np.zeros(self.size)
        ordered = 0.0
        fixed = self.kernel(actions) if stationary else None
        for t in range(self.s.days - 1):
            visits += day
            policy = actions if stationary else actions[t]
            ordered += day @ policy
            day = (fixed if stationary else self.kernel(policy)) @ day
        visits += day
        if abs(day.sum() - 1) > 1e-9:
            raise ArithmeticError("state probability failed to normalize")
        return np.array([ordered, visits @ self.held, visits @ self.lost,
                         visits @ self.expired, day @ self.held])

    def tune(self):
        # Every target above (life + 1) * cap orders at cap in all states.
        maximum = (self.s.life + 1) * self.s.cap
        grid = list(itertools.product(range(maximum + 1), repeat=2))
        result = {}
        for corrected in (False, True):
            values = []
            for a, b in grid:
                values.append(self.evaluate(self.targets(a, b, corrected), stationary=True))
            result[corrected] = np.asarray(values)
        return np.asarray(grid), result
