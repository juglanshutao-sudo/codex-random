"""PACE graph parser. Keep original multiplicities for provenance."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Graph:
    n: int
    records: tuple

    def neighbors(self):
        result = {v: set() for v in range(1, self.n + 1)}
        for u, v in self.records:
            if u != v:
                result[u].add(v)
                result[v].add(u)
        return result


def lines(text):
    for number, row in enumerate(text.splitlines(), 1):
        if row.startswith("c"):
            continue
        fields = row.split()
        if not fields:
            raise ValueError(f"line {number}: blank record")
        yield number, fields


def numbers(fields, line):
    if any(not x.isascii() or not x.isdecimal() for x in fields):
        raise ValueError(f"line {line}: expected decimal nonnegative integers")
    return [int(s) for s in fields]


def parse_graph(text):
    records = iter(lines(text))
    number, header = next(records, (0, []))
    if len(header) != 4 or header[:2] != ["p", "tw"]:
        raise ValueError("expected p tw VERTICES EDGE_RECORDS as first record")
    n, m = numbers(header[2:], number)
    edges = []
    for number, fields in records:
        if len(fields) != 2:
            raise ValueError(f"line {number}: expected two edge endpoints")
        u, v = numbers(fields, number)
        if not (1 <= u <= n and 1 <= v <= n):
            raise ValueError(f"line {number}: endpoint outside 1..{n}")
        edges.append((u, v))
    if len(edges) != m:
        raise ValueError(f"declared {m} edge records, received {len(edges)}")
    return Graph(n, tuple(edges))
