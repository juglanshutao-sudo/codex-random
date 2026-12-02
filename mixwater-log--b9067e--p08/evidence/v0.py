"""Independent arithmetic spike. Decimal operations run in both temperature scales."""
from decimal import Decimal as D
from pathlib import Path
import json

doc = json.loads((Path(__file__).resolve().parents[1] / "references/published-readings.json").read_text())
c = lambda f: (D(f) - 32) * 5 / 9
def known(row):
    return [row[k] for k in ("room", "flour", "preferment") if k in row]

for case in doc["published_calibration_cases"]:
    inputs = known(case) + [case["water"]]
    factor = len(inputs) * case["actual"] - sum(inputs)
    cd = len(inputs) * c(case["actual"]) - sum(map(c, inputs))
    assert factor == case.get("expected_factor_delta_F", case.get("derived_factor_delta_F"))
    assert abs(cd - D(factor) * 5 / 9) < D("1e-9")
    print(f"{case['id']}: {factor} Δ°F = {cd:.4f} Δ°C")
for case in doc["independent_planning_examples"]:
    inputs = known(case)
    n = len(inputs) + 1
    base = n * case["target"] - sum(inputs)
    water = base - case["factor_delta_F"]
    water_c = n * c(case["target"]) - sum(map(c, inputs)) - D(case["factor_delta_F"]) * 5 / 9
    assert water == case["water"] and abs(water_c - c(water)) < D("1e-9")
    print(f"{case['id']}: water {water} °F = {water_c:.4f} °C")
assert base - 28 == 65
bad = 3*c(76) - c(72) - c(74) - c(24)
print(f"wrong absolute conversion of 24 Δ°F predicts {bad:.4f} °C instead of {c(58):.4f} °C")
assert abs(bad - c(58)) > 17
runs = {"mixer": [20, 24, 28]}
assert sorted(3 * 76 - 72 - 74 - k for k in runs["mixer"]) == [54,58,62]
assert not runs.get("hand", [])
print("constructed mixer water envelope: 54, 58, 62 °F; hand group: 0 records")
