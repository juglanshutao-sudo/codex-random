"""Frozen first experiment: recover the Catalan coefficients from g = x + g²."""
g = [0, 1]
for degree in range(2, 9):
    g.append(sum(g[i] * g[degree - i] for i in range(1, degree)))
print("x - x^2; coefficients of g modulo x^9:", g)
assert g == [0, 1, 1, 2, 5, 14, 42, 132, 429]
