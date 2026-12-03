"""Exact undirected Chinese postman CLI."""
import argparse
import csv
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import heappop, heappush
import json
import os
from pathlib import Path
import sys
import tempfile


MAX_ODD = 20
MAX_EDGES = 20_000


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), "expected a JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    require(not missing, f"missing fields: {sorted(missing)}")
    require(not extra, f"unsupported fields: {sorted(extra)}")


def label(value):
    return isinstance(value, str) and bool(value.strip())


def integer(value):
    return type(value) is int and value >= 0


class Graph:
    def __init__(self, data):
        fields(data, ("start", "edges"), ("directed",))
        require(data.get("directed", False) is False, "only undirected graphs are supported")
        self.start = data["start"]
        require(label(self.start), "start must be a nonblank string")
        rows = data["edges"]
        require(isinstance(rows, list) and len(rows) <= MAX_EDGES,
                f"edges must be an array with at most {MAX_EDGES} entries")
        self.edges = {}
        self.adj = defaultdict(list)
        self.adj[self.start] = []
        for row in rows:
            fields(row, ("id", "u", "v", "weight"))
            edge_id, u, v, weight = (row[key] for key in ("id", "u", "v", "weight"))
            require(all(label(item) for item in (edge_id, u, v)), "edge id and endpoints must be nonblank strings")
            require(edge_id not in self.edges, f"duplicate edge id: {edge_id!r}")
            require(integer(weight), f"weight must be a nonnegative integer on {edge_id!r}")
            self.edges[edge_id] = (u, v, weight)
            self.adj[u].append((v, edge_id, weight))
            self.adj[v].append((u, edge_id, weight))
        visited = {self.start}
        frontier = [self.start]
        while frontier:
            for node, _, _ in self.adj[frontier.pop()]:
                if node not in visited:
                    visited.add(node)
                    frontier.append(node)
        require(len(visited) == len(self.adj), "graph disconnected from start")
        self.odd = sorted(v for v, neighbors in self.adj.items() if len(neighbors) % 2)
        require(len(self.odd) <= MAX_ODD, f"{len(self.odd)} odd vertices exceeds exact limit {MAX_ODD}")

    def advance(self, node, edge_id):
        require(isinstance(edge_id, str) and edge_id in self.edges, f"unknown edge id: {edge_id!r}")
        u, v, weight = self.edges[edge_id]
        require(node == u or node == v, f"edge {edge_id!r} does not touch {node!r}")
        return (v if node == u else u), weight


def shortest(graph, source):
    distances = {source: 0}
    parents = {}
    heap = [(0, source)]
    while heap:
        cost, here = heappop(heap)
        if cost != distances[here]:
            continue
        for other, edge, weight in graph.adj[here]:
            new = cost + weight
            if other not in distances or new < distances[other]:
                distances[other] = new
                parents[other] = (here, edge)
                heappush(heap, (new, other))
    return distances, parents


def matching(graph):
    odd = graph.odd
    matrix = []
    parents = []
    for source in odd:
        dist, prev = shortest(graph, source)
        matrix.append([dist[target] for target in odd])
        parents.append(prev)
    choices = {}

    @lru_cache(None)
    def cost(mask):
        if not mask:
            return 0
        first = mask & -mask
        i = first.bit_length() - 1
        rest = mask ^ first
        candidates = rest
        best = None
        while candidates:
            bit = candidates & -candidates
            j = bit.bit_length() - 1
            proposal = matrix[i][j] + cost(rest ^ bit)
            if best is None or proposal < best:
                best = proposal
                choices[mask] = j
            candidates ^= bit
        return best

    mask = (1 << len(odd)) - 1
    optimum = cost(mask)
    pairs = []
    while mask:
        i = (mask & -mask).bit_length() - 1
        j = choices[mask]
        node = odd[j]
        reverse_path = []
        while node != odd[i]:
            node, edge = parents[i][node]
            reverse_path.append(edge)
        pairs.append({"from": odd[i], "to": odd[j], "edges": reverse_path[::-1], "cost": matrix[i][j]})
        mask ^= (1 << i) | (1 << j)
    cost.cache_clear()
    return optimum, pairs


def solve(graph):
    extra, pairs = matching(graph)
    instances = list(graph.edges)
    for pair in pairs:
        instances.extend(pair["edges"])
    adjacency = defaultdict(list)
    for instance, edge in enumerate(instances):
        u, v, _ = graph.edges[edge]
        adjacency[u].append((v, instance))
        adjacency[v].append((u, instance))
    used = bytearray(len(instances))
    stack = [(graph.start, None)]
    reversed_steps = []
    while stack:
        node, incoming = stack[-1]
        neighbors = adjacency[node]
        while neighbors and used[neighbors[-1][1]]:
            neighbors.pop()
        if neighbors:
            target, instance = neighbors.pop()
            used[instance] = 1
            stack.append((target, (node, target, instances[instance])))
        else:
            stack.pop()
            if incoming is not None:
                reversed_steps.append(incoming)
    seen = set()
    steps = []
    for source, target, edge in reversed(reversed_steps):
        steps.append({"from": source, "to": target, "edge": edge,
                      "weight": graph.edges[edge][2], "repeat": edge in seen})
        seen.add(edge)
    base = sum(edge[2] for edge in graph.edges.values())
    return {"format": "route-spool/1", "start": graph.start, "odd": graph.odd,
            "pairs": pairs, "cost": {"base": base, "extra": extra, "total": base + extra}, "walk": steps}


def replay(graph, plan):
    fields(plan, ("format", "start", "odd", "pairs", "cost", "walk"))
    require(plan["format"] == "route-spool/1" and plan["start"] == graph.start, "wrong format or start")
    require(plan["odd"] == graph.odd, "odd vertices do not match")
    require(isinstance(plan["walk"], list) and isinstance(plan["pairs"], list), "walk and pairs must be arrays")
    counts = Counter()
    total = 0
    here = graph.start
    for i, step in enumerate(plan["walk"], 1):
        fields(step, ("from", "to", "edge", "weight", "repeat"))
        edge = step["edge"]
        other, weight = graph.advance(here, edge)
        require(step["from"] == here and step["to"] == other, f"wrong endpoints at step {i}")
        require(integer(step["weight"]) and step["weight"] == weight, f"wrong weight at step {i}")
        require(step["repeat"] is (counts[edge] > 0), f"wrong repeat flag at step {i}")
        counts[edge] += 1
        total += weight
        here = other
    require(here == graph.start, "walk is open")
    require(counts.keys() == graph.edges.keys(), "walk misses required edges")
    claimed = []
    copies = Counter()
    extra = 0
    for pair in plan["pairs"]:
        fields(pair, ("from", "to", "cost", "edges"))
        source, target = pair["from"], pair["to"]
        require(label(source) and label(target) and isinstance(pair["edges"], list), "invalid pair")
        node, path_cost = source, 0
        for edge in pair["edges"]:
            node, weight = graph.advance(node, edge)
            path_cost += weight
            copies[edge] += 1
        require(node == target and integer(pair["cost"]) and pair["cost"] == path_cost, "wrong pair path or cost")
        claimed.extend((source, target))
        extra += path_cost
    require(sorted(claimed) == graph.odd, "pair endpoints must partition odd vertices")
    # Both the closed walk and the base graph plus the claimed paths have
    # even degree at every vertex. Their nonnegative difference is even too,
    # so its edge instances split into closed detours (including self-loops).
    free_steps = 0
    for edge, (_, _, weight) in graph.edges.items():
        spare = counts[edge] - 1 - copies[edge]
        require(spare >= 0, f"walk lacks a claimed copy of {edge!r}")
        require(spare == 0 or weight == 0, f"unmatched repeat has positive cost on {edge!r}")
        free_steps += spare
    base = sum(row[2] for row in graph.edges.values())
    expected = {"base": base, "extra": extra, "total": total}
    fields(plan["cost"], expected)
    require(all(integer(v) for v in plan["cost"].values()) and plan["cost"] == expected, "wrong cost breakdown")
    optimum, _ = matching(graph)
    require(extra == optimum and total == base + optimum, "walk is not optimal")
    report = {"valid": True, "closed_at": here, "edges_covered": len(counts), "steps": len(plan["walk"]),
              "cost": expected}
    if free_steps:
        report["zero_cost_detour_steps"] = free_steps
    return report


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def import_csv(path, start, columns):
    logical = ("id", "u", "v", "weight")
    require(len(set(columns)) == len(logical), "CSV column mapping must use four distinct names")
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, [])
            require(len(header) == 4 and set(header) == set(columns),
                    f"CSV header must contain exactly these columns: {columns}")
            positions = [header.index(name) for name in columns]
            for row in reader:
                require(len(rows) < MAX_EDGES, f"CSV exceeds {MAX_EDGES} edges")
                require(len(row) == 4, f"CSV line {reader.line_num}: expected 4 fields")
                mapped = dict(zip(logical, (row[pos] for pos in positions)))
                weight = mapped["weight"].strip()
                require(weight.isascii() and weight.isdecimal(),
                        f"CSV line {reader.line_num}: weight must be a nonnegative decimal integer")
                mapped["weight"] = int(weight)
                rows.append(mapped)
        except csv.Error as error:
            raise Invalid(f"CSV line {reader.line_num}: {error}") from error
    data = {"start": start, "directed": False, "edges": rows}
    Graph(data)
    return data


def emit(obj, path):
    payload = json.dumps(obj, indent=2, ensure_ascii=True) + "\n"
    if path is None:
        sys.stdout.write(payload)
        return
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_text(payload, encoding="utf8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    run = modes.add_parser("solve", help="find an exact minimum-cost closed walk")
    run.add_argument("graph", type=Path)
    run.add_argument("-o", "--output", type=Path)
    check = modes.add_parser("verify", help="replay the saved walk and check optimality")
    check.add_argument("graph", type=Path)
    check.add_argument("plan", type=Path)
    convert = modes.add_parser("import-csv", help="convert an undirected CSV edge table to a validated JSON graph")
    convert.add_argument("graph", metavar="CSV", type=Path)
    convert.add_argument("--start", required=True, help="vertex label to start and end at")
    convert.add_argument("--columns", nargs=4, default=["id", "u", "v", "weight"],
                         metavar=("ID", "FROM", "TO", "WEIGHT"), help="header names in role order")
    convert.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            emit(replay(Graph(load(args.graph)), load(args.plan)), None)
        else:
            require(args.output is None or args.output.resolve() != args.graph.resolve(), "output would replace input")
            if args.command == "import-csv":
                result = import_csv(args.graph, args.start, args.columns)
            else:
                result = solve(Graph(load(args.graph)))
            emit(result, args.output)
    except (ValueError, OSError, RecursionError) as error:
        print(f"route-spool: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
