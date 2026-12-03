"""Finite normal-play partizan games. Arena IDs denote option *sets*, not values."""
import hashlib
from functools import wraps


class Limit(Exception):
    pass


class Budget:
    def __init__(self, limit=50000):
        self.limit = limit
        self.used = 0

    def take(self):
        if self.used >= self.limit:
            raise Limit(f"状态上限 {self.limit} 已用尽")
        self.used += 1


def remembered(method):
    @wraps(method)
    def run(self, *args):
        memo = self.tables.setdefault(method.__name__, {})
        if args not in memo:
            self.budget.take()
            memo[args] = method(self, *args)
        return memo[args]
    return run


MAX_INTEGER = 128


CLASS_NAMES = {'L': '左恒胜', 'R': '右恒胜', 'N': '先手胜', 'P': '后手胜'}


class Arena:
    def __init__(self, budget=None):
        self.budget = budget or Budget()
        self.pool = {}
        self.nodes = []
        self.digests = []
        self.tables = {}
        self.trace = []
        self.zero = self.node([], [])

    def node(self, left, right):
        ordered = lambda ids: tuple(sorted(set(ids), key=self.digests.__getitem__))
        pair = (ordered(left), ordered(right))
        if pair not in self.pool:
            self.budget.take()
            idx = len(self.nodes)
            self.pool[pair] = idx
            self.nodes.append(pair)
            code = len(pair[0]).to_bytes(8, 'big') + b''.join(
                self.digests[i] for side in pair for i in side)
            self.digests.append(hashlib.sha256(code).digest())
        return self.pool[pair]

    @remembered
    def leq(self, g, h):
        if g == h:
            return True
        return (not any(self.leq(h, gl) for gl in self.nodes[g][0])
                and not any(self.leq(hr, g) for hr in self.nodes[h][1]))

    def compare(self, g, h):
        return {(True, True): '=', (True, False): '<', (False, True): '>',
                (False, False): '||'}[self.leq(g, h), self.leq(h, g)]

    def outcome(self, g):
        return {'=': 'P', '<': 'R', '>': 'L', '||': 'N'}[self.compare(g, self.zero)]

    @remembered
    def negative(self, g):
        left, right = self.nodes[g]
        return self.node([self.negative(x) for x in right],
                         [self.negative(x) for x in left])

    def add(self, g, h):
        return self._sum(min(g, h), max(g, h))

    @remembered
    def _sum(self, g, h):
        if g == self.zero:
            return h
        options = []
        for side in (0, 1):
            options.append([self.add(x, h) for x in self.nodes[g][side]]
                           + [self.add(g, y) for y in self.nodes[h][side]])
        return self.node(*options)

    def integer(self, n):
        g = self.zero
        for _ in range(abs(n)):
            g = self.node([g], []) if n > 0 else self.node([], [g])
        return g

    def change(self, current, side, removed, replacement, reason, witness):
        options = [list(children) for children in self.nodes[current]]
        options[side].remove(removed)
        options[side].extend(replacement)
        after = self.node(*options)
        self.trace.append(dict(rule=reason, side='LR'[side], before=current,
                               option=removed, witness=witness, inserted=tuple(replacement),
                               after=after))
        return after

    @remembered
    def canonical(self, g):
        normalized = []
        for side, options in enumerate(self.nodes[g]):
            children = {}
            for original in options:
                child = self.canonical(original)
                if child in children:
                    self.trace.append(dict(rule='equivalent', side='LR'[side], before=g,
                                           option=original, witness=children[child],
                                           common=child))
                else:
                    children[child] = original
            normalized.append(children)
        current = self.node(*normalized)
        while True:
            following = self.simplify_one(current)
            if following is None:
                return current
            current = following

    def simplify_one(self, g):
        # Drop one at a time: simultaneous deletion could erase an equality class.
        for side, options in enumerate(self.nodes[g]):
            for old in options:
                for other in options:
                    if old == other:
                        continue
                    if self.leq(old, other) if side == 0 else self.leq(other, old):
                        return self.change(g, side, old, (), 'dominated', other)
        for side, options in enumerate(self.nodes[g]):
            for old in options:
                for reply in self.nodes[old][1 - side]:
                    if self.leq(reply, g) if side == 0 else self.leq(g, reply):
                        return self.change(g, side, old, self.nodes[reply][side],
                                           'reversible', reply)
        return None

    @remembered
    def label(self, g):
        """Bound inline expansion. A named DAG supplies the full structure."""
        if g == self.zero:
            return '0'
        left, right = self.nodes[g]
        if left == right == (self.zero,):
            return '*'
        if (len(left), len(right)) in ((1, 0), (0, 1)):
            child = self.label((left or right)[0])
            if child.lstrip('-').isdigit():
                n = int(child)
                if left and 0 <= n < MAX_INTEGER:
                    return str(n + 1)
                if right and -MAX_INTEGER < n <= 0:
                    return str(n - 1)
        sides = [','.join(self.label(x) for x in group) for group in (left, right)]
        form = '{' + '|'.join(sides) + '}'
        return form if len(form) <= 120 else 'pd_' + self.digests[g].hex()
