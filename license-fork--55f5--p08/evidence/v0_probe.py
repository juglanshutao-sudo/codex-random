"""Compare a compact OR choice certificate with all explicit alternatives."""
from itertools import product

# Higher means a better match to the policy. 2=allow, 1=review, 0=deny.
checked = 0
for decisions in product(range(3), repeat=6):
    groups = [decisions[i:i + 2] for i in range(0, 6, 2)]
    assignments = list(product(*groups))
    exhaustive = max(min(assignment) for assignment in assignments)
    picks = [group.index(max(group)) for group in groups]
    witness = min(group[i] for group, i in zip(groups, picks))
    assert witness == exhaustive
    checked += 1
print(f"{checked} policies, 8 assignments each, all compact witnesses agree")
print(f"40 pairs: {2**40} possible assignments, 40 local OR decisions")
