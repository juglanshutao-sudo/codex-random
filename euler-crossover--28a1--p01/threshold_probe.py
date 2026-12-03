"""Reproduce the V1 cutoff and certify both sides using a separate alternating sum."""
from crossover import F, analyse, truth_value

q = F(1, 3)
reference, digits = truth_value(q, "log", 1)
low = sum((-q)**j / (j+1) for j in range(200))
high = low + q**200 / 201
estimate = F(1, 2)
for name, tolerance in [("V1_decimal", reference - estimate),
                        ("strictly_below", low - estimate),
                        ("strictly_above", high - estimate)]:
    result = analyse(q, "log", 1, tolerance)
    hit = result["first_within_tolerance"]["euler"]
    print(name, "tol =", tolerance, "N =", hit, "ref_digits =", digits)
    assert hit == (1 if name == "strictly_above" else None)
