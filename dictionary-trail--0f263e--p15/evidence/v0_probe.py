"""Finite truth table for calibrating head overlap; this is not the product solver."""
from itertools import product

atoms = ('Int', 'Bool')
pairs = list(product(atoms, repeat=2))
for left, right in pairs:
    # SamePair requires identical arguments; LeftInt also demands an unavailable Tag.
    matching = [name for name, yes in [('SamePair', left == right), ('LeftIntNeedsTag', left == 'Int')] if yes]
    feasible = [name for name in matching if name == 'SamePair']
    print((left, right), 'head matches', matching, 'satisfiable', feasible)
