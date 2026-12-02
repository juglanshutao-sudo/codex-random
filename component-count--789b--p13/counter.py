"""Deterministic component-caching DPLL with an explicit domain and a proof DAG."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import prod
from heapq import heapify, heappop, heappush


def normalize(rows):
    clean = set()
    for row in rows:
        literals = set(row)
        if not any(-x in literals for x in literals):
            clean.add(tuple(sorted(literals)))
    return tuple(sorted(clean))


def assign(rows, literal):
    return tuple(sorted({tuple(x for x in c if x != -literal)
                         for c in rows if literal not in c}))


def propagate(rows):
    # Every active clause stores its length and the xor of its remaining literals.
    # A singleton's xor equals its only literal, even for signed integers.
    agenda = [(c[0], i) for i, c in enumerate(rows) if len(c) == 1]
    if not agenda or not rows[0]:
        return rows, []
    heapify(agenda)
    incidence = defaultdict(list)
    sizes = []
    remainders = []
    for i, clause in enumerate(rows):
        remainder = 0
        for lit in clause:
            incidence[lit].append(i)
            remainder ^= lit
        sizes.append(len(clause))
        remainders.append(remainder)
    units = []
    conflict = False
    while agenda and not conflict:
        lit, source = heappop(agenda)
        if sizes[source] != 1:
            continue
        units.append(lit)
        for index in incidence[lit]:
            sizes[index] = -1
        for index in incidence[-lit]:
            if sizes[index] < 0:
                continue
            sizes[index] -= 1
            remainders[index] ^= -lit
            if sizes[index] == 1:
                heappush(agenda, (remainders[index], index))
            elif sizes[index] == 0:
                conflict = True
    fixed = set(units)
    remaining = {tuple(x for x in c if -x not in fixed)
                 for i, c in enumerate(rows) if sizes[i] >= 0}
    return tuple(sorted(remaining)), units


def components(rows):
    # Walk the clause-variable incidence graph without building variable cliques.
    incidence = defaultdict(list)
    for i, clause in enumerate(rows):
        for x in clause:
            incidence[abs(x)].append(i)
    remaining = set(incidence)
    groups = []
    for first in sorted(incidence):
        if first not in remaining:
            continue
        pending = [first]
        remaining.remove(first)
        variables = {first}
        clauses = set()
        while pending:
            v = pending.pop()
            for index in incidence[v]:
                if index in clauses:
                    continue
                clauses.add(index)
                for literal in rows[index]:
                    other = abs(literal)
                    if other in remaining:
                        remaining.remove(other)
                        variables.add(other)
                        pending.append(other)
        groups.append((variables, tuple(rows[i] for i in sorted(clauses))))
    return groups


@dataclass(frozen=True)
class Result:
    count: int
    positive: frozenset
    node: int


class CounterEngine:
    def __init__(self, *, decompose=True, cache=True, max_nodes=200_000):
        self.decompose = decompose
        self.cache = cache
        self.max_nodes = max_nodes
        self.nodes = []
        self.memo = {}
        self.stats = dict(calls=0, decisions=0, products=0, units=0,
                          cache_hits=0, conflicts=0, max_depth=0)

    def record(self, step, count, positive=()):
        if len(self.nodes) >= self.max_nodes:
            raise ValueError(f"proof node budget ({self.max_nodes}) exceeded")
        self.nodes.append(step)
        return Result(count, frozenset(positive), len(self.nodes) - 1)

    def solve(self, rows, domain, depth=0):
        self.stats["calls"] += 1
        self.stats["max_depth"] = max(depth, self.stats["max_depth"])
        rows, units = propagate(rows)
        self.stats["units"] += len(units)
        active = {abs(lit) for c in rows for lit in c}
        free = len(domain) - len(units) - len(active)
        if () in rows:
            self.stats["conflicts"] += 1
            core = self.record({"op": "conflict"}, 0)
        elif not rows:
            core = self.record({"op": "true"}, 1)
        elif self.cache and rows in self.memo:
            self.stats["cache_hits"] += 1
            core = self.memo[rows]
        else:
            core = self.search(rows, active, depth)
            if self.cache:
                self.memo[rows] = core
        if not units and not free:
            return core
        positive = core.positive.union(x for x in units if x > 0) if core.count else ()
        return self.record({"op": "reduce", "units": units, "free": free,
                            "child": core.node}, core.count << free, positive)

    def search(self, rows, active, depth):
        groups = components(rows) if self.decompose else []
        if len(groups) > 1:
            self.stats["products"] += 1
            results = [self.solve(clauses, variables, depth + 1) for variables, clauses in groups]
            factors = [{"variables": sorted(variables), "child": result.node}
                       for (variables, _), result in zip(groups, results)]
            count = prod(result.count for result in results)
            positives = frozenset().union(*(r.positive for r in results)) if count else ()
            return self.record({"op": "product", "factors": factors}, count, positives)
        frequency = Counter(abs(lit) for c in rows for lit in c)
        pivot = min(frequency, key=lambda v: (-frequency[v], v))
        self.stats["decisions"] += 1
        children = [self.solve(assign(rows, lit), active - {pivot}, depth + 1)
                    for lit in (-pivot, pivot)]
        low, high = children
        positives = low.positive if low.count else high.positive | {pivot}
        return self.record({"op": "decision", "variable": pivot, "false": low.node,
                            "true": high.node}, low.count + high.count, positives)


def count(instance, **options):
    engine = CounterEngine(**options)
    domain = set(range(1, instance.variables + 1))
    result = engine.solve(normalize(instance.rows), domain)
    witness = [v if v in result.positive else -v for v in range(1, instance.variables + 1)]
    return {"format": "component-count/1", "input_sha256": instance.sha256,
            "models": str(result.count), "witness": witness if result.count else None,
            "stats": engine.stats, "root": result.node, "nodes": engine.nodes}
