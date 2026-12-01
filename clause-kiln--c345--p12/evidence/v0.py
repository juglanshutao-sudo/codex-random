"""First experiment: explicit synchronous transitive closure of a directed cycle."""
edges = {("dock", "press"), ("press", "oven"), ("oven", "press")}
paths = set(edges)
empty_loop = set()
print("0", sorted(paths))
for tick in range(1, 100):
    discovered = {(a, c) for a, b in paths for b2, c in edges if b == b2} - paths
    print(tick, sorted(discovered))
    if not discovered:
        break
    paths |= discovered
assert len(paths) == 6
assert not {(a, b) for a, b in empty_loop}
