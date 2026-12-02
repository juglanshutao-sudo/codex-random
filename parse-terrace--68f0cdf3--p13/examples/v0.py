"""Compare independent Catalan closed form to exact counts and end ranks."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terrace import Grammar

g = Grammar(json.loads((ROOT / "examples/catalan.json").read_text()))
print("n  chart_nodes  packed_families  parse_count  formula  last_rank_root_split")
for n in (2, 3, 4, 8, 20, 40):
    f = g.parse(["a"] * n)
    expected = math.comb(2*n-2, n-1) // n
    split = f.witness(expected)["steps"][0]["split"]
    assert f.count == expected and split == n - 1
    print(n, f.node_count, f.family_count, f.count, expected, split)
