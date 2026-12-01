"""Independent feasibility probe using a literal missed first visit to 31."""
from itertools import combinations

course = ["31", "45", "31", "80"]
card = [("31", None), ("45", 90), ("31", 135), ("80", 172)]
times = [0] + [t for _, t in card] + [200]
legs = [None if a is None or b is None else b-a for a, b in zip(times, times[1:])]
assert legs == [None, None, 45, 37, 28]
print("Explicit missed first 31: leg seconds", legs)
observed = ["31", "80"]
positions = [c for c in combinations(range(len(course)), 2)
             if [course[i] for i in c] == observed]
assert positions == [(0, 3), (2, 3)]
print("Omitted controls with one 31: possible zero-based assignments", positions)
