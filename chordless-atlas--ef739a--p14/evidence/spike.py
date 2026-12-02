"""Check a constructive lemma: a hole through x uses one component outside N[x]."""
from itertools import combinations, permutations


def reaches(adj, start, end, allowed):
    frontier = [(start, [start])]
    seen = {start}
    for node, path in frontier:
        for nxt in sorted(adj[node] & allowed - seen):
            if nxt == end:
                return path + [end]
            seen.add(nxt)
            frontier.append((nxt, path + [nxt]))
    return []


def candidate(adj):
    for center, neighborhood in enumerate(adj):
        for a, b in combinations(sorted(neighborhood), 2):
            if b not in adj[a]:
                allowed = set(range(len(adj))) - {center} - neighborhood | {a, b}
                path = reaches(adj, a, b, allowed)
                if path:
                    return [center] + path
    return []


def cycle(adj, order):
    size = len(order)
    return size >= 4 and all((v in adj[u]) == (j-i in (1, size-1))
                             for i, u in enumerate(order)
                             for j, v in enumerate(order) if i < j)


def main():
    edges = list(combinations(range(5), 2))
    holes = 0
    for mask in range(1 << len(edges)):
        adj = [set() for _ in range(5)]
        for i, (a, b) in enumerate(edges):
            if mask >> i & 1:
                adj[a].add(b)
                adj[b].add(a)
        found = candidate(adj)
        expected = any(cycle(adj, p) for k in (4, 5) for s in combinations(range(5), k)
                       for tail in permutations(s[1:]) for p in [(s[0],) + tail])
        assert bool(found) == expected and (not found or cycle(adj, found))
        holes += expected
    print(f"n=5: graphs=1024; graphs with a hole={holes}; disagreements=0")


if __name__ == "__main__":
    main()
