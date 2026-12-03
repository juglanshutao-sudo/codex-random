"""Hand-computed V0 experiment, reproducible independently of the CLI."""
steps = [10, -5, 2, 1, 5, -2, 3]
debt = total = positive_only = 0
print("delta_mm  debt_mm  fresh_mm  sum_fresh_mm")
for delta in steps:
    positive_only += max(0, delta)
    fresh = max(delta - debt, 0)
    debt = max(debt - delta, 0)
    total += fresh
    print(f"{delta:8} {debt:8} {fresh:9} {total:13}")
print(f"baseline_positive={positive_only} mm; frontier={total} mm")
assert (positive_only, total, debt) == (21, 14, 0)
