"""独立风险试验，不依赖 V1 求解器。"""
from fractions import Fraction as F
import json
from pathlib import Path

data = json.loads((Path(__file__).parent.parent / "examples/v0.json").read_text())
print("order,delay,degree,A_mean,B_mean,observed_bias,expected_bias,match")
for order, delay, degree, expected in data:
    rows = {"A": [], "B": []}
    for i, block in enumerate(order):
        t = F(i) + (F(delay) if block == "A" else 0)
        rows[block].append(t**degree)
    a, b = [sum(group) / len(group) for group in rows.values()]
    match = a - b == F(expected)
    print(f"{order},{delay},{degree},{a},{b},{a-b},{expected},{match}")
    if not match:
        raise SystemExit(1)
