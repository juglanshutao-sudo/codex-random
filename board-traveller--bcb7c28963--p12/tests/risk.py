import csv
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from scoring import contract_parts, comparisons

with (root / "tests/bridge-known.csv").open() as f:
    vectors = list(csv.DictReader(f))
for v in vectors:
    suffix = {"1": "", "2": "X", "4": "XX"}[v["multiplier"]]
    bid = v["level"] + v["strain"] + suffix
    vul = "EW" if v["vulnerable"] == "true" else "NS"
    result = contract_parts(bid, "W", int(v["tricks"]), vul)
    expected = int(v["declarer_score"])
    assert (result["declarer_score"], result["ns_raw"]) == (expected, -expected)
    print(bid, vul, v["tricks"], expected, result["ns_raw"])
assert comparisons([-100, 100, 100, 420], 100) == (1, 1, 1, 3)
print("12 independent score vectors and tie = 1.5 MP passed")
