"""Integer-only location arithmetic on a bounded square board."""
from collections import defaultdict
from copy import deepcopy
import json
from itertools import combinations
import random

FORMAT = "margin-counters/v1"
MAX_SIDE = 25
MAX_STEPS = 20_000


class RuleError(ValueError):
    pass


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise RuleError(f"{name} must be an integer in {low}..{high}")
    return value


def bits(number):
    return [i for i in range(number.bit_length()) if number & (1 << i)]


class Board:
    def __init__(self, a, b, side):
        self.side = integer(side, "side", 1, MAX_SIDE)
        self.a = integer(a, "factor A", 0, (1 << min(side, 24)) - 1)
        self.b = integer(b, "factor B", 0, (1 << min(side, 24)) - 1)
        self.live = {f"o{i}.{j}": (i, j) for i in bits(a) for j in bits(b)}
        self.origins = dict(self.live)
        self.parents = {}
        self.steps = []

    def rim(self, exponent):
        i = min(exponent, self.side - 1)
        return i, exponent - i

    def children(self, ident):
        if ident in self.origins:
            return [ident]
        if ident not in self.parents:
            raise RuleError(f"unknown counter {ident}")
        return sorted(o for child in self.parents[ident] for o in self.children(child))

    def buckets(self):
        cells = defaultdict(list)
        for ident, cell in self.live.items():
            cells[cell].append(ident)
        return cells

    def state(self):
        if any(cell != self.rim(sum(cell)) for cell in self.live.values()):
            return "playing"
        stacks = {cell for cell, ids in self.buckets().items() if len(ids) > 1}
        if not stacks:
            return "canonical"
        if stacks == {(self.side - 1, self.side - 1)}:
            return "overflow"
        return "playing"

    def value(self):
        return sum(1 << (i + j) for i, j in self.live.values())

    def claim(self):
        return {"state": self.state(), "value": self.value(),
                "counters": {k: list(v) for k, v in sorted(self.live.items())}}

    def record(self):
        return {"format": FORMAT, "a": self.a, "b": self.b, "side": self.side,
                "steps": deepcopy(self.steps), "claim": self.claim()}

    def origin_witness(self):
        if self.state() != "canonical":
            raise RuleError("origin grouping by margin weight requires a canonical board")
        return {sum(cell): self.children(ident) for ident, cell in self.live.items()}

    def apply(self, action):
        """Validate all operands before consuming either counter."""
        if len(self.steps) >= MAX_STEPS:
            raise RuleError(f"trace limit is {MAX_STEPS} steps")
        if not isinstance(action, dict) or set(action) not in ({"slide", "to"}, {"carry", "to"}):
            raise RuleError("expected {slide,to} or {carry,to}")
        target = action["to"]
        if not isinstance(target, list) or len(target) != 2:
            raise RuleError("destination must have two integer coordinates")
        x, y = (integer(v, "coordinate", 0, self.side - 1) for v in target)
        if "slide" in action:
            ids = [action["slide"]]
        else:
            ids = action["carry"]
            if not isinstance(ids, list) or len(ids) != 2:
                raise RuleError("carry takes two counters")
        if any(not isinstance(t, str) or t not in self.live for t in ids):
            raise RuleError(f"missing or spent counter in {ids}")
        i, j = self.live[ids[0]]
        if len(ids) == 1:
            if (x-i, y-j) not in ((1, -1), (-1, 1)):
                raise RuleError("slide exactly one equal-weight diagonal square")
            self.live[ids[0]] = (x, y)
            normalized = {"slide": ids[0], "to": [x, y]}
        else:
            if ids[0] == ids[1] or self.live[ids[1]] != (i, j):
                raise RuleError("carry requires two distinct live counters in the same square")
            if (x-i, y-j) not in ((1, 0), (0, 1)):
                raise RuleError("carry to one neighboring square of double weight")
            child = f"m{len(self.parents) + 1}"
            parents = sorted(ids)
            for parent in parents:
                del self.live[parent]
            self.live[child] = (x, y)
            self.parents[child] = tuple(parents)
            normalized = {"carry": parents, "to": [x, y]}
        self.steps.append(normalized)

    def finish(self, order="first", seed=None):
        """Transport to the L-shaped rim then combine locally in ascending weights."""
        if order not in ("first", "last"):
            raise RuleError("order must be first or last")
        rng = random.Random(seed) if seed is not None else None
        ids = sorted(self.live, reverse=(order == "last"))
        if rng:
            rng.shuffle(ids)
        for ident in ids:
            i, j = self.live[ident]
            while i < self.side - 1 and j:
                i, j = i + 1, j - 1
                self.apply({"slide": ident, "to": [i, j]})
        for k in range(2 * self.side - 2):
            cell = self.rim(k)
            group = sorted(t for t, p in self.live.items() if p == cell)
            while len(group) > 1:
                if rng:
                    pair = rng.sample(group, 2)
                else:
                    pair = group[:2] if order == "first" else group[-2:]
                self.apply({"carry": pair, "to": list(self.rim(k + 1))})
                for t in pair:
                    group.remove(t)

    def moves(self):
        """List both slide directions and both possible carry directions."""
        for (i, j), ids in sorted(self.buckets().items()):
            for target in ((i+1, j-1), (i-1, j+1)):
                if all(0 <= v < self.side for v in target):
                    for t in sorted(ids):
                        yield {"slide": t, "to": list(target)}
            for target in ((i + 1, j), (i, j + 1)):
                if all(0 <= v < self.side for v in target):
                    for pair in combinations(sorted(ids), 2):
                        yield {"carry": list(pair), "to": list(target)}


def replay(record, at=None):
    if not isinstance(record, dict) or set(record) != {"format","a","b","side","steps","claim"}:
        raise RuleError("invalid transcript fields")
    if record["format"] != FORMAT:
        raise RuleError("unsupported transcript format")
    actions = record["steps"]
    if not isinstance(actions, list) or len(actions) > MAX_STEPS:
        raise RuleError("invalid or overlong step list")
    if at is not None:
        integer(at, "step", 0, len(actions))
    board = Board(record["a"], record["b"], record["side"])
    for n, action in enumerate(actions, 1):
        try:
            board.apply(action)
        except RuleError as err:
            raise RuleError(f"step {n}: {err}") from err
    expected = board.claim()
    # JSON exact typing matters: True and 1, or 2.0 and 2, compare equal in Python.
    def canonical(x):
        return json.dumps(x, sort_keys=True, allow_nan=False, separators=(",", ":"))
    if canonical(record["claim"]) != canonical(expected):
        raise RuleError(f"after step {len(actions)}: recorded claim disagrees with replay")
    if at is not None and at != len(actions):
        board = Board(record["a"], record["b"], record["side"])
        for action in actions[:at]:
            board.apply(action)
    return board
