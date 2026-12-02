"""Recognize chordal graphs by maximum cardinality search and emit certificates."""
import argparse
import heapq
import json
from collections import deque
from itertools import combinations

from graphio import components, graph, read_json


def mcs(adj, group):
    """Tie-break by label; dense components avoid one stale heap item per edge."""
    n = len(group)
    degree_sum = sum(len(adj[v]) for v in group)
    if 6 * degree_sum >= n * (n-1):
        score = dict.fromkeys(sorted(group), 0)
        trace = []
        while score:
            # max keeps the first key on ties; deleting keys preserves order.
            v = max(score, key=score.__getitem__)
            trace.append((v, score.pop(v)))
            for u in adj[v]:
                if u in score:
                    score[u] += 1
        return trace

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
            missing = [u for u in later if u != parent and u not in adj[parent]]
            if missing:
                return v, parent, min(missing)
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


def summarize(adj, proof, details):
    """Keep each component to a few lines, even when its certificate is long."""
    print(f"{len(adj)} vertices, {sum(map(len, adj.values()))//2} edges; chordal={str(proof['chordal']).lower()}")
    for (root, trace, fail), entry in zip(details, proof["components"]):
        print(f"\nComponent {root!r} | {len(trace)} vertices | {entry['kind']}")
        seq = entry["vertices"]
        if fail:
            v, a, b = fail
            print(f"  Reverse order fails at {v!r}: later neighbors {a!r} and {b!r} have no edge.")
            example = " -- ".join(map(repr, seq[:4]))
            if len(seq) > 4:
                example += f" ... ({len(seq)-4} more)"
            print(f"  Induced cycle of length {len(seq)} starts {example}")
        else:
            # Selected MCS neighbors are exactly the later vertices in the PEO.
            # The first eliminated member of any clique witnesses its size.
            pivot, score = max(trace, key=lambda step: step[1])
            print(f"  Maximum clique size {score+1}, witnessed when removing {pivot!r}.")
            print(f"  Elimination order runs from {seq[0]!r} to {seq[-1]!r}.")
    print("\nUse solve for the complete certificate or explain for each elimination step.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["solve", "explain", "summary"])
    parser.add_argument("graph", help="UTF-8 JSON graph or - for stdin")
    args = parser.parse_args()
    try:
        adj = graph(read_json(args.graph))
        details = None if args.action == "solve" else []
        proof = solve(adj, details)
        if details is None:
            print(json.dumps(proof, ensure_ascii=False, indent=2))
        elif args.action == "summary":
            summarize(adj, proof, details)
        else:
            describe(adj, proof, details)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"atlas: {exc}\n")


if __name__ == "__main__":
    main()
