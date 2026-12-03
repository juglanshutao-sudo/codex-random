"""A relation-only audit against two independently supplied enumeration strategies."""
from sympy import __version__
from sympy.combinatorics.free_groups import free_group
from sympy.combinatorics.fp_groups import FpGroup

F, s, t = free_group("s,t")
group = FpGroup(F, [s**2, t**3, (s*t)**2])
fake = [[0] * 4]
for word in [[0, 0], [2, 2, 2], [0, 2, 0, 2], [0, 1], [2, 3]]:
    state = 0
    for letter in word:
        state = fake[state][letter]
    assert state == 0
print("All three relators and both inverse pairs close on the one-row candidate.")
print("SymPy", __version__)
for H, name, expected in [([s], "<s>", 3), ([], "1", 6)]:
    for strategy in ["relator_based", "coset_table_based"]:
        table = group.coset_enumeration(H, strategy=strategy)
        table.compress()
        print(name, strategy, "rows", len(table.table))
        assert len(table.table) == expected
