"""Read the exported reports and compare against published tables/graph readings."""
import json
from math import isclose
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "examples"
cases = [
    ("memphis-617", [95.46,88.65,80.87,60.12,24.30,10.37,3.89], 0.015),
    ("memphis-450", [100,97.80,92.32,88.41,83.10,75.30,62], 0.01),
]
for name, printed, tolerance in cases:
    report = json.loads((root / (name + ".sieve.json")).read_text())
    inp, res = report["input"], report["result"]
    recovered = sum(x["retained_g"] for x in inp["sieves"]) + inp["pan_g"]
    assert isclose(recovered, res["recovered_g"])
    print(name, "source_g", inp["initial_g"], "recovered_g", recovered)
    errors = [abs(row["passing_pct"]-ref) for row,ref in zip(res["rows"], printed, strict=True)]
    assert max(errors) <= tolerance
    print("max published passing difference, percentage points:", round(max(errors), 6))
    if name == "memphis-617":
        for target, diameter in [(10,0.14),(30,0.27),(60,0.42)]:
            q = next(p for p in res["percentiles"] if p["percent"] == target)
            assert abs(q["mm"] - diameter) < 0.01
            print(f"D{target}: computed {q['mm']:.6f} mm; source graph {diameter:.2f} mm")
    else:
        q = next(p for p in res["percentiles"] if p["percent"] == 50)
        assert q["kind"] == "below" and q["upper_mm"] == 0.075
        print("D50: below 0.075 mm; source pan share rounds to 62.00%")
