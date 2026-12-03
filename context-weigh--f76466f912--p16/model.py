"""Sparse binary context tree. Observed node updates visit the newest bit first."""
from dataclasses import dataclass
from fractions import Fraction
from math import log2, log1p, log
from operator import mul, add


class Exact:
    unit = Fraction(1)
    product = staticmethod(mul)

    @staticmethod
    def kt_step(count, total):
        return Fraction(2 * count + 1, 2 * total + 2)

    @staticmethod
    def mean(a, b):
        return (a + b) / 2

    @staticmethod
    def ratio(a, b):
        return a / b

    @staticmethod
    def log_value(a):
        return log2(a.numerator) - log2(a.denominator)

    @staticmethod
    def half(a):
        return a / 2


class Log:
    # Natural log1p preserves the smaller term in a base-2 log-sum.
    unit = 0.0
    product = staticmethod(add)

    @staticmethod
    def kt_step(count, total):
        return log2((2 * count + 1) / (2 * total + 2))

    @staticmethod
    def mean(a, b):
        hi, lo = max(a, b), min(a, b)
        return hi - 1 + log1p(2 ** (lo - hi)) / log(2)

    @staticmethod
    def ratio(a, b):
        return 2 ** (a - b)

    @staticmethod
    def log_value(a):
        return a

    @staticmethod
    def half(a):
        return a - 1


@dataclass
class Node:
    counts: list
    kt: object
    weighted: object


class ContextTree:
    def __init__(self, history, exact=True):
        if len(history) > 24 or any(bit not in "01" for bit in history):
            raise ValueError("history must contain 0 to 24 binary digits")
        self.depth = len(history)
        self.history = history
        self.ops = Exact if exact else Log
        self.empty = Node([0, 0], self.ops.unit, self.ops.unit)
        self.nodes = {1: Node([0, 0], self.ops.unit, self.ops.unit)}

    def _path(self):
        # Heap indices encode a path in newest-first order; node 1 is root.
        path = [1]
        for char in reversed(self.history):
            path.append(2 * path[-1] + int(char))
        return path

    def _candidate(self, bit, commit=False):
        if bit not in ("0", "1"):
            raise ValueError("observation must be a single binary digit")
        digit = int(bit)
        ops = self.ops
        path = self._path()
        updated_child = None
        for level in range(self.depth, -1, -1):
            key = path[level]
            node = self.nodes.get(key, self.empty)
            factor = ops.kt_step(node.counts[digit], sum(node.counts))
            kt = ops.product(node.kt, factor)
            weighted = kt
            if updated_child is not None:
                sibling = self.nodes.get(path[level + 1] ^ 1, self.empty)
                weighted = ops.mean(kt, ops.product(updated_child, sibling.weighted))
            if commit:
                if node is self.empty:
                    node = self.nodes[key] = Node([0, 0], ops.unit, ops.unit)
                node.counts[digit] += 1
                node.kt, node.weighted = kt, weighted
            updated_child = weighted
        if commit and self.depth:
            self.history = self.history[1:] + bit
        return updated_child

    def predict(self):
        old = self.nodes[1].weighted
        return tuple(self.ops.ratio(self._candidate(bit), old) for bit in "01")

    def forecast_by_depth(self):
        """Partition the forecast by the active leaf of a posterior tree draw."""
        reach = self.ops.ratio(self.ops.unit, self.ops.unit)
        rows = []
        for depth, key in enumerate(self._path()):
            local = self.evidence(key)
            mass = reach * local["stop_posterior"]
            a, b = local["zero"], local["one"]
            kt0 = self.ops.kt_step(a, a+b)
            kt1 = self.ops.kt_step(b, a+b)
            rows.append({"depth": depth, "suffix": local["suffix"], "mass": mass,
                         "p0_contribution": mass * self.ops.ratio(kt0, self.ops.unit),
                         "p1_contribution": mass * self.ops.ratio(kt1, self.ops.unit)})
            reach *= local["split_posterior"]
        return rows

    def observe(self, bit):
        old = self.nodes[1].weighted
        return self.ops.ratio(self._candidate(bit, commit=True), old)

    def evidence(self, key=1):
        """Local model terms, conditional on all ancestors having split."""
        ops = self.ops
        node = self.nodes.get(key, self.empty)
        leaf = key.bit_length() == self.depth + 1
        stop = node.kt if leaf else ops.half(node.kt)
        split = None
        if not leaf:
            left = self.nodes.get(2 * key, self.empty)
            right = self.nodes.get(2 * key + 1, self.empty)
            split = ops.half(ops.product(left.weighted, right.weighted))
        return {
            "suffix": bin(key)[3:][::-1],
            "zero": node.counts[0], "one": node.counts[1],
            "kt": node.kt, "weighted": node.weighted,
            "stop_joint": stop, "split_joint": split,
            "stop_posterior": ops.ratio(stop, node.weighted),
            "split_posterior": 0 if leaf else ops.ratio(split, node.weighted),
        }
