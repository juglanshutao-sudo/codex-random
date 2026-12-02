"""Recognize chordal graphs by maximum cardinality search and emit certificates."""
import argparse
import heapq
import json
from collections import deque
from itertools import combinations

from graphio import components, graph, read_json


def mcs(adj, group):
    """Lexicographically first maximum-score vertex, with lazy heap updates."""
    score = dict.fromkeys(group, 0)
    heap = [(0, v) for v in group]
    heapq.heapify(heap)
    trace = []
    while score:
        negative, v = heapq.heappop(heap)
        if score.get(v) != -negative:
            continue
        trace.append((v, score.pop(v)))
        for u in adj[v]:
            if u in score:
                score[u] += 1
                heapq.heappush(heap, (-score[u], u))
    return trace


def obstruction(adj, order):
    rank = {v: i for i, v in enumerate(order)}
    for v in order:
        later = [u for u in adj[v] if rank[u] > rank[v]]
        if later:
            parent = min(later, key=rank.__getitem__)
            for u in sorted(later):
                if u != parent and u not in adj[parent]:
                    return v, parent, u
    return None


def path(adj, start, end, allowed):
    previous, queue = {start: None}, deque([start])
    while queue:
        v = queue.popleft()
        if v == end:
            seq = []
            while v is not None:
                seq.append(v)
                v = previous[v]
            return seq[::-1]
        for u in sorted(adj[v] & allowed):
            if u not in previous:
                previous[u] = v
                queue.append(u)
    raise AssertionError("boundary endpoints must connect through the component")


def hole(adj, group, first):
    # For each center find a component outside its closed neighborhood. Its
    # boundary must be a clique unless a shortest path closes a hole at center.
    for center in [first, *sorted(group - {first})]:
        neighbors = adj[center]
        for outside in components(adj, group - neighbors - {center}):
            boundary = set()
            for v in outside:
                boundary.update(adj[v] & neighbors)
            for a, b in combinations(sorted(boundary), 2):
                if b not in adj[a]:
                    return [center] + path(adj, a, b, outside | {a, b})
    raise AssertionError("MCS rejected a graph with no hole")


def solve(adj, explain=None):
    entries = []
    for group in components(adj, adj):
        trace = mcs(adj, group)
        order = [v for v, _ in reversed(trace)]
        fail = obstruction(adj, order)
        kind = "hole" if fail else "peo"
        seq = hole(adj, group, fail[0]) if fail else order
        entries.append({"kind": kind, "vertices": seq})
        if explain is not None:
            explain.append((min(group), trace, fail))
    return {"format": "chordless-atlas/1", "chordal": all(e["kind"] == "peo" for e in entries), "components": entries}


def describe(adj, proof, details):
    print(f"{len(adj)} vertices, {sum(map(len, adj.values()))//2} edges; chordal={str(proof['chordal']).lower()}")
    for (root, trace, fail), entry in zip(details, proof["components"]):
        print(f"\nComponent {root!r} | {len(trace)} vertices")
        print("  MCS selection (already selected neighbors):")
        print("  " + ", ".join(f"{v!r} ({score})" for v, score in trace))
        seq = entry["vertices"]
        if fail:
            v, a, b = fail
            print(f"  Reverse order fails at {v!r}: later neighbors {a!r} and {b!r} have no edge.")
            print(f"  Induced {len(seq)}-cycle: " + " -- ".join(repr(u) for u in seq + [seq[0]]))
        else:
            print("  Remove in this order; each remaining neighborhood is a clique:")
            live = set(seq)
            for v in seq:
                live.remove(v)
                print(f"    {v!r}: {sorted(adj[v] & live)!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["solve", "explain"])
    parser.add_argument("graph", help="UTF-8 JSON graph or - for stdin")
    args = parser.parse_args()
    try:
        adj = graph(read_json(args.graph))
        details = [] if args.action == "explain" else None
        proof = solve(adj, details)
        if details is None:
            print(json.dumps(proof, ensure_ascii=False, indent=2))
        else:
            describe(adj, proof, details)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"atlas: {exc}\n")


if __name__ == "__main__":
    main()
