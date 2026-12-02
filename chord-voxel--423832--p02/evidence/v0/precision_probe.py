"""Compare the represented separation of two boundary events at a near-corner."""
from fractions import Fraction as Q
import json

rows = []
for k in [6,12,18]:
    epsilon = Q(1,10**k)
    first = (1-epsilon)/2
    second = Q(1,2)
    rows.append({"epsilon": str(epsilon), "rational_gap": str(second-first),
                 "binary64_gap": float(second)-float(first)})
print(json.dumps(rows, indent=2))
