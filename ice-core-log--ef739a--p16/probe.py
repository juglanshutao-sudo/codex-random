"""V0: prune a split that fits the training well but fails on another well."""
from statistics import median

samples = {"T":[(1, "S"), (2, "S"), (3, "S"), (4, "L")],
           "V":[(4, "S"), (None, "S")], "U":[(99, "L")]}
assert len(set(samples)) == 3
fill = median(x for x, _ in samples["T"])
def branch(x):
    return "L" if (fill if x is None else x) > 3.5 else "S"
errors = sum(branch(x) != y for x, y in samples["V"])
leaf_errors = sum(y != "S" for _, y in samples["V"])
assert fill == 2.5 and (errors, leaf_errors) == (1, 0)
print(f"train-only median {fill}; validation errors split={errors}, leaf={leaf_errors}")
print("Held-out U remains separate; validation selects the training-majority leaf.")
