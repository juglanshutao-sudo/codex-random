"""Hand-checkable V0, independent of the main simulator."""
from fractions import Fraction
from itertools import product

values = (1, -1, 1, -1)
for design, choices in (
    ("systematic", ((0, 2), (1, 3))),
    ("stratified", product((0, 1), (2, 3))),
):
    estimates = [Fraction(sum(values[i] for i in sample), 2) for sample in choices]
    mse = sum(x*x for x in estimates) / len(estimates)
    assert sum(estimates) == 0
    assert mse == {"systematic": 1, "stratified": Fraction(1, 2)}[design]
    print(design, "sample means", [int(x) for x in estimates], "MSE", mse)
