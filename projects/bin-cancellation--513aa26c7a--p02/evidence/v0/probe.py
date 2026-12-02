"""Two-stratum feasibility check; run from the project root."""
from csv import DictReader
from fractions import Fraction as F

with open("examples/cancellation.csv", encoding="utf-8") as stream:
    rows = list(DictReader(stream))
total = sum(int(row["n"]) for row in rows)
residuals = [int(row["events"]) - int(row["n"]) * F(row["p"]) for row in rows]
pooled = abs(sum(residuals)) / total
fine = sum(map(abs, residuals)) / total
loss = 2 * min(sum(max(x, 0) for x in residuals),
               sum(max(-x, 0) for x in residuals)) / total
assert (pooled, fine, loss) == (0, F(9, 50), F(9, 50))
print("n =", total, "residual event counts =", *map(str, residuals))
print("pooled =", pooled, "fine =", fine, "cancelled =", loss)
