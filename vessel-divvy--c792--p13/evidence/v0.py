"""Three-way exchange direction, checked by enumerating all 6 assignments."""
from itertools import permutations

scores = ((2, 8, 1), (1, 2, 8), (8, 1, 2))
baseline = [scores[i][i] for i in range(3)]
better = []
for p in permutations(range(3)):
    utility = [scores[i][g] for i, g in enumerate(p)]
    if all(after > before for after, before in zip(utility, baseline)):
        better.append(p)
    print(f"goods {p} -> utilities {utility}")
assert better == [(1, 2, 0)]
print("Only the forward successor rotation strictly improves every participant.")
