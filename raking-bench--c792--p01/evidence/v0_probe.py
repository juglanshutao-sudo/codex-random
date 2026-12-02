"""Hand-sized feasibility probe. These values and cases are outside the study grid."""
from fractions import Fraction as F

a = [[F(8), F(2)], [F(1), F(9)]]
rows, cols = [F(40), F(60)], [F(70), F(30)]
after_rows = [[x * t / sum(r) for x in r] for r, t in zip(a, rows)]
sums = list(map(sum, zip(*after_rows)))
fit = [[x * t / s for x, t, s in zip(row, cols, sums)] for row in after_rows]
err = max(abs(sum(row) - t) for row, t in zip(fit, rows))
print("one-sweep row error / total =", err / sum(rows))
print("one-sweep column totals =", *map(sum, zip(*fit)))
print("odds ratio before and after =", a[0][0] * a[1][1] / (a[0][1] * a[1][0]),
      fit[0][0] * fit[1][1] / (fit[0][1] * fit[1][0]))
assert err > 0 and list(map(sum, zip(*fit))) == cols
