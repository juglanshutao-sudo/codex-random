"""Small V0 feasibility/cost experiment; enumerate assignments directly."""
from itertools import product

old = (0, 1, 2)
edges = [(0, 1), (1, 2), (2, 3), (0, 0)]
solutions = {places for places in product(*edges) if len(set(places)) == len(places)}
cost = min(sum(x != y for x, y in zip(old, places)) for places in solutions)
print("Before fourth key:", old)
print("Placements after fourth key:", sorted(solutions))
print("Minimum relocated residents:", cost)
edges.append((0, 1))
print("Assignments after fifth local key:", sum(
    len(set(places)) == len(places) for places in set(product(*edges))))
print("Local demand:", len(edges), "capacity:", len(set().union(*edges)))
