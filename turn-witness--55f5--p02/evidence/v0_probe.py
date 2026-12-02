"""Feasibility probe: two integer vectors with a determinant of exactly -1."""
import json

n = 2**27
p, q = n * (n + 2), (n + 1) * (n + 1)
rounded_det = float(n) * float(n + 2) - float(n + 1) * float(n + 1)
record = {
    "points": [[0, 0], [n, n + 1], [n + 1, n + 2]],
    "integer_products": [p, q],
    "exact_determinant": p - q,
    "binary64_determinant": rounded_det,
    "observed_lost_sign": p - q == -1 and rounded_det == 0,
}
print(json.dumps(record, indent=2))
raise SystemExit(0 if record["observed_lost_sign"] else 1)
