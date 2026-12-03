"""Verify an exported retiming report against its input without calling the solver."""
import argparse
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from heapq import heappop, heappush
import json
from pathlib import Path
import sys

from retimer import SCALE, distinct_keys, fields, parse, ticks


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    """Read exact output ticks. A path sum can exceed the largest input delay."""
    require(type(value) in (int, str, Decimal), "expected a time value")
    try:
        t = Decimal(value)
    except InvalidOperation:
        raise ValueError("invalid time") from None
    require(t.is_finite() and 0 <= t <= 100 * 10**12, "time outside circuit range")
    if t == 0:
        return 0
    require(t >= Decimal("0.000001"), "time below one tick")
    p, q = t.as_integer_ratio()
    n, remainder = divmod(p * SCALE, q)
    require(remainder == 0, "time is off grid")
    return n


def longest(delays, edges):
    """Memoized incoming dependency traversal, independently of solver DP."""
    incoming = {v: [] for v in delays}
    for e in edges:
        incoming[e.v].append(e.u)
    active = set()

    @lru_cache(None)
    def visit(v):
        require(v not in active, "combinational cycle in circuit")
        active.add(v)
        earlier = max((visit(u) for u in incoming[v]), default=0)
        active.remove(v)
        return earlier + delays[v]

    return {v: visit(v) for v in delays}


class Checker:
    def __init__(self, model):
        self.delays, es, self.target = parse(model)
        self.edges = {e.id: e for e in es}
        self.counts = {e.id: e.w for e in es}
        self.outgoing = {v: [] for v in self.delays}
        for e in es:
            self.outgoing[e.u].append(e)
        self.pairs = {}

    def pair(self, u, v):
        # First minimize only register counts. All minimum paths are exactly
        # paths through tight edges; with no zero-weight cycle these form a DAG.
        if u not in self.pairs:
            dist = {u: 0}
            queue = [(0, u)]
            while queue:
                w, node = heappop(queue)
                if dist[node] != w:
                    continue
                for e in self.outgoing[node]:
                    new = w + e.w
                    if e.v not in dist or new < dist[e.v]:
                        dist[e.v] = new
                        heappush(queue, (new, e.v))
            tight = [e for e in self.edges.values()
                     if e.u in dist and dist[e.u] + e.w == dist[e.v]]
            times = longest({t: self.delays[t] for t in dist}, tight)
            self.pairs[u] = dist, times
        dist, times = self.pairs[u]
        return dist[v], times[v]

    def walk(self, u, v, ids, counts):
        require(isinstance(ids, list) and u in self.delays and v in self.delays, "invalid path")
        w, d = 0, self.delays[u]
        for key in ids:
            e = self.edges[key]
            require(e.u == u, f"path breaks at {key}")
            u = e.v
            w += counts[key]
            d += self.delays[u]
        require(u == v, "path ends at wrong vertex")
        return w, d

    def critical(self, path, counts):
        fields(path, ["from", "to", "delay", "edges"], "critical path")
        zero = [self.edges[k] for k, w in counts.items() if not w]
        maximum = max(longest(self.delays, zero).values())
        w, d = self.walk(path["from"], path["to"], path["edges"], counts)
        require(w == 0 and d == maximum == number(path["delay"]), "critical path mismatch")
        return d

    def feasible(self, report, target):
        r = report["potentials"]
        require(isinstance(r, dict) and r.keys() == self.delays.keys()
                and all(type(i) is int for i in r.values()), "invalid integer potentials")
        counts = {}
        require(isinstance(report["edges"], list), "invalid edge list")
        for row in report["edges"]:
            fields(row, ["id", "from", "to", "before", "after"], "retimed edge")
            e = self.edges[row["id"]]
            require(e.id not in counts and (row["from"], row["to"]) == (e.u, e.v),
                    f"wrong edge identity on {e.id}")
            require(type(row["before"]) is int and row["before"] == e.w,
                    f"wrong source count on {e.id}")
            n = row["after"]
            require(type(n) is int and n == e.w + r[e.v] - r[e.u] and n >= 0,
                    f"wrong retimed count on {e.id}")
            counts[e.id] = n
        require(counts.keys() == self.edges.keys(), "missing retimed edge")
        require(self.critical(report["after"], counts) <= target, "retimed path exceeds target")

    def infeasible(self, proof, target):
        fields(proof, ["cycle", "sum"], "negative witness")
        cycle = proof["cycle"]
        require(isinstance(cycle, list) and cycle, "empty constraint cycle")
        total = 0
        for i, b in enumerate(cycle):
            fields(b, ["from", "to", "bound", "reason"], "constraint")
            u, v, bound = b["to"], b["from"], b["bound"]
            require(type(bound) is int and cycle[i-1]["to"] == v, "disconnected constraint cycle")
            reason = b["reason"]
            if reason["kind"] == "edge":
                fields(reason, ["kind", "id"], "edge reason")
                e = self.edges[reason["id"]]
                require((u, v, bound) == (e.u, e.v, e.w), "wrong edge constraint")
            else:
                fields(reason, ["kind", "W", "D", "path"], "timing reason")
                require(reason["kind"] == "timing" and type(reason["W"]) is int, "invalid timing reason")
                w, d = self.walk(u, v, reason["path"], self.counts)
                require((w, d) == (reason["W"], number(reason["D"])) == self.pair(u, v),
                        "path does not support reported W/D")
                require(d > target and w - 1 == bound, "timing bound does not follow from path")
            total += bound
        require(type(proof["sum"]) is int and total == proof["sum"] < 0, "invalid negative sum")

    def target_report(self, report, target):
        status = report["status"]
        extra = ["potentials", "after", "edges"] if status == "feasible" else ["witness"]
        fields(report, ["status", "target", "before", *extra], "target report")
        require(number(report["target"]) == target, "target does not match requested period")
        self.critical(report["before"], self.counts)
        if status == "feasible":
            self.feasible(report, target)
        else:
            require(status == "infeasible", "unknown target result")
            self.infeasible(report["witness"], target)

    def check(self, report, override=None):
        if report["status"] == "optimal":
            require(override is None, "optimal report takes no target override")
            fields(report, ["status", "minimum_period", "attainment", "lower"], "optimal report")
            period = number(report["minimum_period"])
            require(period > 0, "minimum period must be positive")
            high, low = report["attainment"], report["lower"]
            require(high["status"] == "feasible" and low["status"] == "infeasible",
                    "optimal proof requires an attainment and a contradiction")
            self.target_report(high, period)
            self.target_report(low, period - 1)
            require(number(high["after"]["delay"]) == period, "minimum differs from attained delay")
            return
        target = self.target if override is None else ticks(override, "target")
        self.target_report(report, target)


def read(path):
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=distinct_keys,
                      parse_float=Decimal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--target", help="same target override used for this report")
    args = parser.parse_args()
    try:
        checker = Checker(read(args.model))
        report = read(args.report)
        checker.check(report, args.target)
    except (ValueError, KeyError, IndexError, TypeError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "rejected", "message": str(exc)}))
        return 2
    print(json.dumps({"status": "verified", "checked": report["status"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
