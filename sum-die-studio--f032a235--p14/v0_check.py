"""Executable coefficient / posterior / EM feasibility check."""
import itertools
import json
import math
from die import FAIR, counts, objective, tables, update

p = (.1, .15, .25, .05, .15, .30)
grid = tables(p, 3)
fair = tables(FAIR, 2)[2]
triangle = [min(s - 1, 13 - s) / 36 for s in range(2, 13)]
triangle_error = max(abs(math.exp(x) - y) for x, y in zip(fair[2:], triangle))
max_p_error = max_count_error = 0
for n in (1, 2, 3):
    for s in range(n, n * 6 + 1):
        seqs = [(seq, math.prod(p[j - 1] for j in seq))
                for seq in itertools.product(range(1, 7), repeat=n) if sum(seq) == s]
        mass = sum(w for seq, w in seqs)
        max_p_error = max(max_p_error, abs(mass - math.exp(grid[n][s])))
        expected = [sum(w * seq.count(j) for seq, w in seqs)/mass for j in range(1, 7)]
        max_count_error = max(max_count_error, *(abs(a-b) for a,b in zip(expected, counts(p, grid, n, s))))
freq = {(2, 7): 12, (3, 16): 6, (2, 12): 4}
p2 = update(p, grid, freq, pseudo=0)
improvement = objective(p2, tables(p2, 3), freq, 0) - objective(p, grid, freq, 0)
assert max(triangle_error, max_p_error, max_count_error) <= 1e-12 and improvement > 0
print(json.dumps(dict(triangle_error=triangle_error, mass_error=max_p_error,
                      count_error=max_count_error, unpenalized_loglik_gain=improvement), indent=2))
