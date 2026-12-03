"""Find affine symmetries preserving the eight diamond sites in a conventional cube."""
from itertools import permutations, product

translations = ((0,0,0),(0,2,2),(2,0,2),(2,2,0))
sites = {tuple((x + b) % 4 for x in t) for t in translations for b in (0,1)}
ops = []
for perm in permutations(range(3)):
    for signs in product((-1, 1), repeat=3):
        def rotate(x):
            return tuple(signs[i] * x[perm[i]] for i in range(3))
        for shift in sorted(sites):
            image = {tuple((a+b) % 4 for a,b in zip(rotate(p),shift)) for p in sites}
            if image == sites:
                ops.append((perm,signs,shift))
print("eight diamond sites; signed-permutation-plus-translation symmetries:",len(ops))
for h in [(2,0,0),(2,2,2),(1,1,1)]:
    stabilizers = []
    for perm,signs,t in ops:
        ht=[0,0,0]
        for i in range(3):
            ht[perm[i]]=signs[i]*h[i]
        if tuple(ht) == h:
            stabilizers.append((sum(a*b for a,b in zip(h,t)) % 4, perm, signs,t))
    forbidden=[op for op in stabilizers if op[0]]
    print(h, "symmetry_forced_zero", bool(forbidden), "phase_quarters", sorted(set(x[0] for x in stabilizers)),
          "witness_or_none", forbidden[:1])
