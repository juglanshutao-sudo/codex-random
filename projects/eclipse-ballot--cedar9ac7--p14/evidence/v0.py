"""Can the weakest arc plus a threshold cut explain a direct loss?"""
from itertools import permutations

nodes = "ABC"
edges = {("A", "B"): 65, ("B", "C"): 75, ("C", "A"): 60}
for start, end in (("A", "C"), ("C", "A")):
    choices = []
    for length in range(2):
        for middle in permutations(set(nodes) - {start, end}, length):
            path = (start, *middle, end)
            strengths = [edges.get(pair, 0) for pair in zip(path, path[1:])]
            choices.append((min(strengths), path))
    strength, path = max(choices)
    reached = {start}
    for _ in nodes:
        reached.update(b for (a, b), w in edges.items() if a in reached and w > strength)
    assert end not in reached
    print(start, end, strength, "via", " ".join(path), "cut", sorted(reached))
