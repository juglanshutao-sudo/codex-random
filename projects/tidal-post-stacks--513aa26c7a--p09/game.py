"""Tidal Post Stacks. Immutable rule states contain (visible seal, total weight)."""
from dataclasses import dataclass
import hashlib
import json
import random

MARKS = "ABCD"
NAMES = dict(zip(MARKS, ("锚", "桥", "帆", "灯")))


@dataclass(frozen=True)
class Deal:
    seed: int
    cards: tuple
    orders: tuple

    def as_dict(self):
        return {"seed": self.seed, "cards": self.cards, "orders": self.orders}

    @property
    def code(self):
        encoded = json.dumps(self.as_dict(), separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()[:10].upper()

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict) or type(obj.get("seed")) != int:
            raise ValueError("种子必须是整数")
        def pairs(key, lo, hi, max_weight):
            values = obj.get(key)
            if not isinstance(values, list) or not lo <= len(values) <= hi:
                raise ValueError(f"{key} 数量错误")
            for item in values:
                if (not isinstance(item, list) or len(item) != 2
                    or item[0] not in tuple(MARKS) or type(item[1]) != int
                    or not 1 <= item[1] <= max_weight):
                    raise ValueError(f"{key} 纹章或邮重错误")
            return tuple(map(tuple, values))
        cards = pairs("cards", 9, 12, 9)
        orders = pairs("orders", 3, 3, 108)
        if sum(w for _, w in cards) != sum(w for _, w in orders):
            raise ValueError("卡牌和到站单总重不相等")
        return cls(obj["seed"], cards, orders)


def actions(row, orders):
    """Positions are zero-based internally. L/R always denotes the pile kept on top."""
    for i, pair in enumerate(row):
        if orders and pair == orders[0]:
            yield ("S", i)
        if i + 1 < len(row):
            mark, weight = pair
            next_mark, next_weight = row[i+1]
            if mark == next_mark or weight == next_weight:
                yield ("L", i)
                yield ("R", i)


def advance(row, orders, action):
    k, i = action
    if k == "S":
        return row[:i] + row[i+1:], orders[1:]
    mark = row[i + (k == "R")][0]
    total = row[i][1] + row[i+1][1]
    return row[:i] + ((mark, total),) + row[i+2:], orders


def branches(row, orders):
    # Two covers with the same visible mark can lead to exactly the same future.
    seen = set()
    for move in actions(row, orders):
        dest = advance(row, orders, move)
        if dest not in seen:
            seen.add(dest)
            yield move, dest


class Budget(Exception):
    pass


class Solver:
    def __init__(self, budget):
        self.limit = budget
        self.memo = {}

    def wins(self, state):
        if state in self.memo:
            return self.memo[state]
        if len(self.memo) >= self.limit:
            raise Budget("局面搜索预算已用完")
        row, orders = state
        # Every action removes one pile, so this graph is acyclic.
        self.memo[state] = False
        if not row:
            self.memo[state] = not orders
        else:
            for _, child in branches(row, orders):
                if self.wins(child):
                    self.memo[state] = True
        return self.memo[state]

    def opening(self, deal):
        return [(mv, self.wins(dest)) for mv, dest in branches(deal.cards, deal.orders)]


def generate(seed, n=9, max_weight=3, marks=3, budget=45000,
             attempts=300, tickets=None):
    if not (9 <= n <= 12 and 1 <= max_weight <= 9 and 1 <= marks <= 4):
        raise ValueError("牌数 9–12，单牌重量上限 1–9，章数 1–4")
    if not (1 <= budget <= 200000 and 1 <= attempts <= 5000):
        raise ValueError("预算须在 1–200000，抽样次数须在 1–5000")
    if tickets is not None:
        if (len(tickets) != 3 or any(m not in MARKS[:marks] or w < 1 for m,w in tickets)
            or not n <= sum(w for _,w in tickets) <= n*max_weight):
            raise ValueError("指定三单的章或总重超出可生成范围")
    rng = random.Random(seed)
    spent = 0
    for attempt in range(1, attempts+1):
        cards = tuple((rng.choice(MARKS[:marks]), rng.randint(1,max_weight)) for _ in range(n))
        if tickets:
            if sum(w for _,w in cards) != sum(w for _,w in tickets):
                continue
            orders = tickets
        else:
            # Construct a reachable three-stack target, then test every opening.
            row = cards
            while len(row) > 3:
                choices = list(branches(row, ()))
                if not choices:
                    break
                row, _ = rng.choice(choices)[1]
            if len(row) != 3:
                continue
            orders = tuple(rng.sample(row, 3))
        deal = Deal(seed, cards, orders)
        solver = Solver(budget - spent)
        opening = solver.opening(deal)
        spent += len(solver.memo)
        winning = sum(w for _,w in opening)
        if 0 < winning < len(opening):
            return deal, {"attempt":attempt, "search_states":spent,
                          "winning_openings":winning, "openings":len(opening)}
    raise ValueError("抽样次数耗尽，未找到含胜负两种首步的局；可调整种子或条件")
